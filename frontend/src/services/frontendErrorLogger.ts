import type { FrontendErrorEvent } from "../types/contracts";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message || error.name;
  if (typeof error === "string") return error;
  try {
    return JSON.stringify(error) || "Unknown frontend error";
  } catch {
    return "Unknown frontend error";
  }
}

function errorStack(error: unknown): string | undefined {
  return error instanceof Error ? error.stack : undefined;
}

export function reportFrontendError(event: FrontendErrorEvent): void {
  const payload = {
    ...event,
    source: event.source ?? window.location.pathname,
  };

  void fetch(`${API_BASE_URL}/client-logs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    keepalive: true,
  }).catch(() => {
    // Logging failures must not trigger another frontend error report.
  });
}

export function reportReactError(
  type: "react_error" | "react_recoverable",
  error: unknown,
  componentStack?: string | null,
): void {
  reportFrontendError({
    type,
    message: errorMessage(error),
    stack: errorStack(error),
    component_stack: componentStack ?? undefined,
  });
}

export function installFrontendErrorLogging(): void {
  window.addEventListener("error", (event) => {
    if (!event.message) return;
    reportFrontendError({
      type: "window_error",
      message: event.message,
      stack: errorStack(event.error),
      source: event.filename ? new URL(event.filename, window.location.href).pathname : undefined,
      line: event.lineno || undefined,
      column: event.colno || undefined,
    });
  });

  window.addEventListener("unhandledrejection", (event) => {
    reportFrontendError({
      type: "unhandled_rejection",
      message: errorMessage(event.reason),
      stack: errorStack(event.reason),
    });
  });
}
