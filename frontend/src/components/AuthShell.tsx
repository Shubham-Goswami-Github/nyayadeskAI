
"use client";

import type { ReactNode } from "react";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import FloatingChatbot from "@/components/ai/FloatingChatbot";

function AppContent({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth();

  return (
    <>
      {children}
      {!isLoading && user && <FloatingChatbot />}
    </>
  );
}

export default function AuthShell({ children }: { children: ReactNode }) {
  return (
    <AuthProvider>
      <AppContent>{children}</AppContent>
    </AuthProvider>
  );
}
