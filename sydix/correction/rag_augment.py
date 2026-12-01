async def rag_augment(connector, prompt: str, context: str) -> str:
    if not context.strip():
        return await connector.chat(prompt)
    augmented_prompt = (
        f"{prompt}\n\n"
        "Use only the following context. If it does not support an answer, "
        "explicitly say that the context is insufficient.\n\n"
        f"CONTEXT:\n{context.strip()}"
    )
    return (await connector.chat(augmented_prompt)).strip()
