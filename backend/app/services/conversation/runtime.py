from dataclasses import dataclass, field
from uuid import UUID

from app.services.conversation.controller import ConversationController, ConversationState


@dataclass
class RuntimeConversationStore:
    _states: dict[str, ConversationState] = field(default_factory=dict)

    def get(self, conversation_id: UUID) -> ConversationState:
        key = str(conversation_id)
        if key not in self._states:
            self._states[key] = ConversationState()
        return self._states[key]

    def clear(self, conversation_id: UUID) -> None:
        self._states.pop(str(conversation_id), None)


class ConversationRuntime:
    def __init__(self, controller: ConversationController) -> None:
        self.controller = controller
        self.store = RuntimeConversationStore()
