"""Tool: Save, search, list, and delete local notes in SQLite (confirms before overwrite/delete)."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, ToolContext


class NotesTool(BaseTool):
    name = "manage_notes"
    description = (
        "Save, read, search, list, or delete personal notes stored locally in SQLite. "
        "Asks confirmation before overwriting an existing note or deleting a note."
    )
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["save", "get", "list", "delete"],
                "description": "Note action: save, get, list, or delete.",
            },
            "title": {
                "type": "string",
                "description": "Note title (required for save, get, delete).",
            },
            "content": {
                "type": "string",
                "description": "Note body text (required for save).",
            },
            "tags": {
                "type": "string",
                "description": "Optional comma-separated tags for save.",
            },
            "query": {
                "type": "string",
                "description": "Optional search filter for list.",
            },
        },
        "required": ["action"],
    }

    def confirmation_prompt(
        self, context: ToolContext, action: str = "", title: str = "", **_kwargs: Any
    ) -> str | None:
        act = action.strip().lower()
        clean_title = title.strip()
        if act == "delete" and clean_title:
            if context.db.get_note(clean_title):
                return f"Permanently delete the note titled '{clean_title}'?"
        if act == "save" and clean_title:
            if context.db.get_note(clean_title):
                return f"A note titled '{clean_title}' already exists. Overwrite its contents?"
        return None

    def run(
        self,
        context: ToolContext,
        action: str,
        title: str = "",
        content: str = "",
        tags: str = "",
        query: str = "",
        **_kwargs: Any,
    ) -> str:
        act = action.strip().lower()
        clean_title = title.strip()

        if act == "save":
            if not clean_title or not content.strip():
                return "Error: Both 'title' and 'content' are required to save a note."
            saved = context.db.upsert_note(clean_title, content.strip(), tags.strip())
            return f"Saved note '{saved.get('title', clean_title)}'."

        if act == "get":
            if not clean_title:
                return "Error: 'title' is required to read a note."
            note = context.db.get_note(clean_title)
            if not note:
                return f"No note found with title '{clean_title}'."
            tag_part = f" [tags: {note['tags']}]" if note["tags"] else ""
            return f"Note '{note['title']}'{tag_part}:\n{note['content']}"

        if act == "list":
            notes = context.db.list_notes(query.strip())
            if not notes:
                return "No matching notes found." if query.strip() else "You have no saved notes yet."
            lines = ["Saved notes:"]
            for n in notes:
                preview = n["content"].replace("\n", " ")[:60]
                lines.append(f"- {n['title']}: {preview}")
            return "\n".join(lines)

        if act == "delete":
            if not clean_title:
                return "Error: 'title' is required to delete a note."
            ok = context.db.delete_note(clean_title)
            return f"Deleted note '{clean_title}'." if ok else f"Note '{clean_title}' not found."

        return f"Error: Unknown notes action '{action}'."
