export async function* streamResponse(
  response: Response
): AsyncGenerator<string> {
  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error("No response body to read");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const data = line.slice(6);
        if (data === "[DONE]") return;
        try {
          const event = JSON.parse(data);
          // Handle error events from backend
          if (event.type === "error") {
            throw new Error(
              event.message || event.content || "Server error occurred"
            );
          }
          if (event.type === "token" && event.content) {
            yield event.content;
          }
        } catch (e) {
          // Re-throw if it's our own error
          if (
            e instanceof Error &&
            e.message !== "Unexpected end of JSON input"
          ) {
            throw e;
          }
          // Skip malformed JSON
        }
      }
    }
  }
}
