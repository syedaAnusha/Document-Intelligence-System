import { useState } from "react";
import { Upload } from "../components/Upload";
import { Chat } from "../components/Chat";

export function Home() {
  const [hasUploadedDocument, setHasUploadedDocument] = useState(false);

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-6 px-4 py-8">
      <header className="text-center">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">
          Document Intelligence System
        </h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Upload documents and ask questions about them
        </p>
      </header>

      <Upload onUploadSuccess={() => setHasUploadedDocument(true)} />
      <Chat isEnabled={hasUploadedDocument} />
    </div>
  );
}
