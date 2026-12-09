def build_rag_prompt(prompt: str, context: str) -> str:
    """Wrap a user prompt with explicit grounding instructions when context is provided."""
    cleaned = context.strip()
    if not cleaned:
        return prompt
    return (
        f"{prompt}\n\n"
        "Use only the following context. If it does not support an answer, "
        "explicitly say that the context is insufficient.\n\n"
        f"CONTEXT:\n{cleaned}"
    )


async def rag_augment(connector, prompt: str, context: str, system: str = "") -> str:
    augmented_prompt = build_rag_prompt(prompt, context)
    if system:
        reply = await connector.chat(augmented_prompt, system=system)
    else:
        reply = await connector.chat(augmented_prompt)
    return reply.strip() if context.strip() else reply
