# Conversation State Machine

## Chapters

1. `identity_context`
2. `goals`
3. `constraints`
4. `preferences`

## Rules

- Maximum 3 follow-up questions per chapter
- Contradictions are flagged as early as possible
- Conversation ends when all chapters are complete and no unresolved contradictions remain

## Completion

When chapter extraction is complete, the system generates the final roadmap JSON and marks the conversation `complete`.
