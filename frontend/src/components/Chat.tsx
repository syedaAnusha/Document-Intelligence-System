import type { FormEvent } from "react";
import { useChat } from "../hooks/useChat";

interface ChatProps {
  isEnabled: boolean;
}

export function Chat({ isEnabled }: ChatProps) {
  const { question, setQuestion, messages, isLoading, sendQuestion, endRef } =
    useChat(isEnabled);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    sendQuestion();
  }

  return (
    <section className="flex flex-col rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-800">
      <h2 className="border-b border-gray-200 p-4 text-lg font-semibold text-gray-900 dark:border-gray-700 dark:text-gray-100">
        Ask a Question
      </h2>

      <div className="flex h-[360px] flex-1 flex-col gap-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <p className="m-auto text-sm text-gray-400 dark:text-gray-500">
            {isEnabled
              ? "Ask a question about your uploaded document."
              : "Upload a document first to start chatting."}
          </p>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`max-w-[80%] rounded-lg px-4 py-2.5 text-sm leading-relaxed ${
              message.role === "user"
                ? "self-end bg-violet-600 text-white"
                : "self-start bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200"
            }`}
          >
            {message.content}
          </div>
        ))}

        {isLoading && (
          <div className="flex items-center gap-1.5 self-start rounded-lg bg-gray-100 px-4 py-2.5 dark:bg-gray-700">
            <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:0ms]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:150ms]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400 [animation-delay:300ms]" />
          </div>
        )}

        <div ref={endRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="flex gap-2 border-t border-gray-200 p-4 dark:border-gray-700"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask something about your document..."
          disabled={!isEnabled || isLoading}
          className="flex-1 rounded-lg border border-gray-300 bg-transparent px-3 py-2 text-sm outline-none transition-colors placeholder:text-gray-400 focus:border-violet-500 disabled:opacity-50 dark:border-gray-600 dark:placeholder:text-gray-500"
        />
        <button
          type="submit"
          disabled={!isEnabled || isLoading || !question.trim()}
          className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isLoading ? "Thinking..." : "Send"}
        </button>
      </form>
    </section>
  );
}
