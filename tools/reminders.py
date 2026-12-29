"""Tool: Set, list, and delete local reminders stored in SQLite."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from tools.base import BaseTool, ToolContext


class RemindersTool(BaseTool):
    name = "manage_reminders"
    description = (
        "Set, list, or delete local reminders. For 'add', provide 'message' and either "
        "'minutes_from_now' (e.g. 15) or 'remind_at' (ISO local datetime YYYY-MM-DDTHH:MM:SS)."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["add", "list", "delete"],
                "description": "Reminder action: add, list, or delete.",
            },
            "message": {
                "type": "string",
                "description": "Reminder text (required for 'add').",
            },
            "minutes_from_now": {
                "type": "number",
                "description": "Relative minutes from now (e.g. 10, 30).",
            },
            "remind_at": {
                "type": "string",
                "description": "Exact local ISO datetime (YYYY-MM-DDTHH:MM:SS).",
            },
            "reminder_id": {
                "type": "integer",
                "description": "Reminder ID (required for 'delete').",
            },
        },
        "required": ["action"],
    }

    def confirmation_prompt(
        self, context: ToolContext, action: str = "", reminder_id: int | None = None, **_kwargs: Any
    ) -> str | None:
        if action.strip().lower() == "delete" and reminder_id is not None:
            return f"Delete reminder #{reminder_id}?"
        return None

    def run(
        self,
        context: ToolContext,
        action: str,
        message: str = "",
        minutes_from_now: float | None = None,
        remind_at: str | None = None,
        reminder_id: int | None = None,
        **_kwargs: Any,
    ) -> str:
        act = action.strip().lower()

        if act == "add":
            msg = message.strip()
            if not msg:
                return "Error: 'message' is required to add a reminder."
            if minutes_from_now is not None:
                due_dt = datetime.now() + timedelta(minutes=float(minutes_from_now))
                due_iso = due_dt.isoformat(timespec="seconds")
            elif remind_at:
                try:
                    due_dt = datetime.fromisoformat(remind_at.strip())
                    due_iso = due_dt.isoformat(timespec="seconds")
                except ValueError:
                    return f"Error: Invalid ISO datetime '{remind_at}'. Use YYYY-MM-DDTHH:MM:SS."
            else:
                return "Error: Provide either 'minutes_from_now' or 'remind_at'."

            rid = context.db.add_reminder(msg, due_iso)
            return f"Reminder #{rid} set for {due_iso}: '{msg}'."

        if act == "list":
            items = context.db.list_reminders(include_completed=False)
            if not items:
                return "You have no active reminders."
            lines = ["Active reminders:"]
            for it in items:
                lines.append(f"- #{it['id']} at {it['remind_at']}: {it['message']}")
            return "\n".join(lines)

        if act == "delete":
            if reminder_id is None:
                return "Error: 'reminder_id' is required to delete a reminder."
            deleted = context.db.delete_reminder(int(reminder_id))
            return f"Deleted reminder #{reminder_id}." if deleted else f"Reminder #{reminder_id} not found."

        return f"Error: Unknown reminder action '{action}'."
