import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import { installFrontendErrorLogging, reportReactError } from "./services/frontendErrorLogger";

installFrontendErrorLogging();

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Application root element was not found");

createRoot(rootElement, {
  onCaughtError: (error, errorInfo) => reportReactError("react_error", error, errorInfo.componentStack),
  onUncaughtError: (error, errorInfo) => reportReactError("react_error", error, errorInfo.componentStack),
  onRecoverableError: (error, errorInfo) => reportReactError("react_recoverable", error, errorInfo.componentStack),
}).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
