import asyncio, uuid
from typing import Dict
from .notifier import notify

pending_approvals: Dict[str, dict] = {}

class ApprovalGate:
    @staticmethod
    async def request(action: str, details: dict, user_id: str) -> bool:
        approval_id = str(uuid.uuid4())
        pending_approvals[approval_id] = {"action": action, "details": details, "user_id": user_id}
        await notify(user_id, f"⚠️ APPROVAL NEEDED [{approval_id}]: {action}\nDetails: {details}\nReply: APPROVE {approval_id} or DENY {approval_id}")
        # Wait for resolution (simplified; real version would use asyncio.Event)
        for _ in range(60):  # 60 seconds timeout
            await asyncio.sleep(1)
            if approval_id not in pending_approvals:
                return pending_approvals.get(approval_id, {}).get("approved", False)
        pending_approvals.pop(approval_id, None)
        return False

    @staticmethod
    def resolve(approval_id: str, approved: bool) -> bool:
        if approval_id in pending_approvals:
            pending_approvals[approval_id]["approved"] = approved
            del pending_approvals[approval_id]
            return True
        return False

approval_gate = ApprovalGate()
