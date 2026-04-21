from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from agents import (
    DocumentAgent,
    EmailAgent,
    FraudAgent,
    LegalAgent,
    PropertyAgent,
    RagLiteAgent,
    RetailAgent,
    SystemAgent,
)
from tools import (
    EngineResetTool,
    FileReadTool,
    FileWriteTool,
    PythonExecTool,
    SystemHealthTool,
    ToolRegistry,
)
from tools.base_tool import ToolError

from .events import emit_event


@dataclass
class PlanStep:
    description: str
    kind: str
    target: str
    input_data: Dict[str, Any] = field(default_factory=dict)
    status: str = "pending"
    observation: str = ""
    error: str = ""


@dataclass
class ReasoningState:
    goal: str
    user_id: str
    steps: List[PlanStep] = field(default_factory=list)
    current_step: int = 0
    max_steps: int = 6
    final_answer: str = ""


class OrchestratorManager:
    def __init__(self, memory):
        self.memory = memory
        self.agents: Dict[str, object] = {
            "email": EmailAgent(memory),
            "legal": LegalAgent(memory),
            "property": PropertyAgent(memory),
            "retail": RetailAgent(memory),
            "fraud": FraudAgent(memory),
            "document": DocumentAgent(memory),
            "rag": RagLiteAgent(memory),
            "system": SystemAgent(memory),
        }
        self.tools = self._build_tool_registry()
        self._semantic_bootstrap_done = False

    def _build_tool_registry(self) -> ToolRegistry:
        base_dir = Path.cwd().resolve()
        reg = ToolRegistry()
        reg.register(SystemHealthTool())
        reg.register(EngineResetTool())
        reg.register(FileReadTool(base_dir=base_dir))
        reg.register(FileWriteTool(base_dir=base_dir))
        reg.register(PythonExecTool(base_dir=base_dir))
        return reg

    def _keyword_agent(self, text: str) -> str:
        lower = text.lower()
        if "email" in lower or "inbox" in lower:
            return "email"
        if "legal" in lower or "contract" in lower:
            return "legal"
        if "property" in lower or "rent" in lower:
            return "property"
        if "retail" in lower or "shop" in lower or "inventory" in lower:
            return "retail"
        if "fraud" in lower or "scam" in lower:
            return "fraud"
        if "document" in lower or "pdf" in lower:
            return "document"
        if "search" in lower or "remember" in lower or "index" in lower:
            return "rag"
        return "system"

    @staticmethod
    def _extract_json(raw: str) -> dict:
        raw = (raw or "").strip()
        try:
            return json.loads(raw)
        except Exception:
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(raw[start : end + 1])
                except Exception:
                    return {}
        return {}

    def _default_step(self, text: str) -> PlanStep:
        return PlanStep(
            description=text,
            kind="agent",
            target=self._keyword_agent(text),
            input_data={"text": text},
        )

    async def _build_plan(self, text: str) -> List[PlanStep]:
        planner = self.agents["system"]
        prompt = (
            "Create an execution plan for the user goal.\n"
            "Return strict JSON only using this schema:\n"
            '{"goal":"...", "steps":[{"description":"...", "kind":"agent", "target":"system", "input":{}}]}\n'
            "Rules:\n"
            "- kind must be agent or tool.\n"
            "- agent targets: email, legal, property, retail, fraud, document, rag, system.\n"
            "- tool targets: system.health, engine.reset, file.read, file.write, python.exec.\n"
            "- Keep steps between 1 and 4.\n"
            "- Include input object for tool params when needed.\n\n"
            f"Goal: {text}"
        )
        try:
            raw = await planner.call_llm(prompt, system="You are a planning orchestrator.")
            data = self._extract_json(raw)
            steps: List[PlanStep] = []
            for item in data.get("steps", [])[:4]:
                kind = str(item.get("kind", "agent")).lower().strip()
                target = str(item.get("target", "")).lower().strip()
                description = str(item.get("description", "")).strip() or text
                input_data = item.get("input", {})
                if not isinstance(input_data, dict):
                    input_data = {}
                if kind == "tool":
                    if not self.tools.has(target):
                        continue
                    steps.append(
                        PlanStep(
                            description=description,
                            kind="tool",
                            target=target,
                            input_data=input_data,
                        )
                    )
                else:
                    if target not in self.agents:
                        target = self._keyword_agent(description)
                    steps.append(
                        PlanStep(
                            description=description,
                            kind="agent",
                            target=target,
                            input_data=input_data or {"text": description},
                        )
                    )
            if steps:
                return steps
        except Exception:
            pass
        return [self._default_step(text)]

    async def _execute_step(self, state: ReasoningState, step: PlanStep) -> str:
        if step.kind == "tool":
            payload = dict(step.input_data or {})
            if "text" not in payload:
                payload["text"] = step.description
            result = self.tools.execute(step.target, payload, user_id=state.user_id)
            return json.dumps(result, ensure_ascii=True)

        action_prompt = (
            f"Goal: {state.goal}\n"
            f"Current step: {step.description}\n"
            "Perform this step and provide the best available result."
        )
        result = await self.agents[step.target].process(action_prompt, state.user_id)
        return str((result or {}).get("answer", "")).strip()

    async def _synthesize(self, state: ReasoningState) -> str:
        synthesis_context = []
        for idx, step in enumerate(state.steps, 1):
            synthesis_context.append(
                {
                    "step": idx,
                    "kind": step.kind,
                    "target": step.target,
                    "status": step.status,
                    "description": step.description,
                    "observation": step.observation,
                    "error": step.error,
                }
            )
        prompt = (
            f"User goal: {state.goal}\n"
            f"Execution trace: {json.dumps(synthesis_context, ensure_ascii=True)}\n"
            "Write a final user-facing response that is concise, accurate, and action-oriented."
        )
        try:
            draft = await self.agents["system"].call_llm(
                prompt, system="You summarize multi-step agent and tool execution."
            )
            review_prompt = (
                "Review the draft response against the goal and execution trace.\n"
                'Return strict JSON: {"needs_revision": false, "feedback": "..."}\n'
                f"Goal: {state.goal}\n"
                f"Draft: {draft}\n"
                f"Trace: {json.dumps(synthesis_context, ensure_ascii=True)}"
            )
            review_raw = await self.agents["system"].call_llm(
                review_prompt, system="You are a strict critic."
            )
            review = self._extract_json(review_raw)
            needs_revision = bool(review.get("needs_revision", False))
            feedback = str(review.get("feedback", "")).strip()
            emit_event(
                "reasoning.critic",
                {
                    "user_id": state.user_id,
                    "needs_revision": needs_revision,
                    "feedback": feedback,
                },
            )
            if needs_revision and feedback:
                revise_prompt = (
                    f"Revise this draft using critic feedback.\n"
                    f"Draft: {draft}\n"
                    f"Feedback: {feedback}\n"
                    "Return only the revised final answer."
                )
                revised = await self.agents["system"].call_llm(
                    revise_prompt, system="You improve assistant responses."
                )
                return revised
            return draft
        except Exception:
            for step in reversed(state.steps):
                if step.observation:
                    return step.observation
            return "I could not complete the request."

    async def _handle_failed_step(
        self, state: ReasoningState, step: PlanStep, text: str
    ) -> None:
        if len(state.steps) >= state.max_steps:
            return
        repair_prompt = (
            "A plan step failed. Propose exactly one replacement step.\n"
            "Return strict JSON only: "
            '{"description":"...", "kind":"agent", "target":"system", "input":{}}\n'
            "Kinds: agent or tool.\n"
            "Agent targets: email, legal, property, retail, fraud, document, rag, system.\n"
            "Tool targets: system.health, engine.reset, file.read, file.write, python.exec.\n"
            f"Goal: {state.goal}\n"
            f"Failed step kind: {step.kind}\n"
            f"Failed step target: {step.target}\n"
            f"Failed step description: {step.description}\n"
            f"Error: {step.error}\n"
            f"Original user input: {text}"
        )
        try:
            raw = await self.agents["system"].call_llm(
                repair_prompt, system="You repair failed execution plans."
            )
            data = self._extract_json(raw)
            kind = str(data.get("kind", "agent")).lower().strip()
            target = str(data.get("target", "")).lower().strip()
            description = str(data.get("description", "")).strip()
            input_data = data.get("input", {})
            if not isinstance(input_data, dict):
                input_data = {}
            if not description:
                return
            if kind == "tool":
                if not self.tools.has(target):
                    return
            else:
                kind = "agent"
                if target not in self.agents:
                    target = self._keyword_agent(description)
            state.steps.append(
                PlanStep(
                    description=description,
                    kind=kind,
                    target=target,
                    input_data=input_data,
                )
            )
            emit_event(
                "reasoning.replan",
                {
                    "user_id": state.user_id,
                    "reason": "step_failed",
                    "new_step": description,
                    "kind": kind,
                    "target": target,
                },
            )
        except Exception:
            return

    def _bootstrap_semantic_memory(self):
        if self._semantic_bootstrap_done:
            return
        try:
            indexed = self.memory.index_workspace(root_dir=".", max_files=120)
            emit_event("memory.bootstrap", {"indexed_docs": indexed})
        except Exception as exc:
            emit_event("memory.bootstrap", {"indexed_docs": 0, "error": str(exc)})
        finally:
            self._semantic_bootstrap_done = True

    async def route(self, text: str, user_id: str):
        emit_event("user.input", {"user_id": user_id, "text": text})
        self._bootstrap_semantic_memory()
        state = ReasoningState(goal=text, user_id=user_id)
        state.steps = await self._build_plan(text)

        emit_event(
            "reasoning.plan",
            {
                "user_id": user_id,
                "goal": text,
                "steps": [
                    {
                        "description": step.description,
                        "kind": step.kind,
                        "target": step.target,
                        "input": step.input_data,
                    }
                    for step in state.steps
                ],
            },
        )

        while state.current_step < len(state.steps) and state.current_step < state.max_steps:
            step = state.steps[state.current_step]
            step.status = "in_progress"
            emit_event(
                "reasoning.thought",
                {
                    "user_id": user_id,
                    "step_index": state.current_step,
                    "thought": step.description,
                    "kind": step.kind,
                    "target": step.target,
                },
            )
            try:
                observation = await self._execute_step(state, step)
                step.status = "completed"
                step.observation = observation
                emit_event(
                    "reasoning.observation",
                    {
                        "user_id": user_id,
                        "step_index": state.current_step,
                        "status": "completed",
                        "kind": step.kind,
                        "target": step.target,
                        "observation": observation,
                    },
                )
            except (ToolError, Exception) as exc:
                step.status = "failed"
                step.error = str(exc)
                emit_event(
                    "reasoning.observation",
                    {
                        "user_id": user_id,
                        "step_index": state.current_step,
                        "status": "failed",
                        "kind": step.kind,
                        "target": step.target,
                        "error": step.error,
                    },
                )
                await self._handle_failed_step(state, step, text)
            finally:
                state.current_step += 1

        state.final_answer = await self._synthesize(state)
        self.memory.store_long(
            f"orchestrator_{user_id}",
            {
                "goal": state.goal,
                "steps": [
                    {
                        "description": s.description,
                        "kind": s.kind,
                        "target": s.target,
                        "status": s.status,
                        "observation": s.observation,
                        "error": s.error,
                    }
                    for s in state.steps
                ],
                "answer": state.final_answer,
            },
        )
        result = {
            "answer": state.final_answer,
            "agent": "orchestrator",
            "trace": [
                {
                    "description": s.description,
                    "kind": s.kind,
                    "target": s.target,
                    "status": s.status,
                }
                for s in state.steps
            ],
        }
        emit_event("agent.response", {"agent": "OrchestratorManager", "result": result})
        return result


class AgentRouter(OrchestratorManager):
    """Backward-compatible name used by existing imports."""

