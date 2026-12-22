import React, { useEffect, useRef, useState } from "react";
import { PolicyChatView } from "./PolicyChatView";

interface Position {
  x: number;
  y: number;
}

const PANEL_WIDTH = 380;
const PANEL_HEIGHT = 620;
const EDGE_GAP = 12;

function initialPosition(): Position {
  const width = Math.min(PANEL_WIDTH, window.innerWidth - EDGE_GAP * 2);
  const height = Math.min(PANEL_HEIGHT, window.innerHeight - 100);
  return {
    x: Math.max(EDGE_GAP, window.innerWidth - width - 24),
    y: Math.max(EDGE_GAP, window.innerHeight - height - 100),
  };
}

export const FloatingChatAssistant: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [hasOpened, setHasOpened] = useState(false);
  const [position, setPosition] = useState<Position>(initialPosition);
  const panelRef = useRef<HTMLDivElement>(null);
  const dragOffset = useRef<Position | null>(null);

  const openAssistant = () => {
    setHasOpened(true);
    setIsOpen(true);
  };

  const startDrag = (event: React.PointerEvent<HTMLElement>) => {
    if ((event.target as HTMLElement).closest("button")) return;
    dragOffset.current = { x: event.clientX - position.x, y: event.clientY - position.y };
    event.currentTarget.setPointerCapture(event.pointerId);
  };

  const movePanel = (event: React.PointerEvent<HTMLElement>) => {
    if (!dragOffset.current) return;
    const bounds = panelRef.current?.getBoundingClientRect();
    const width = bounds?.width ?? Math.min(PANEL_WIDTH, window.innerWidth - EDGE_GAP * 2);
    const height = bounds?.height ?? Math.min(PANEL_HEIGHT, window.innerHeight - 100);
    setPosition({
      x: Math.min(Math.max(EDGE_GAP, event.clientX - dragOffset.current.x), window.innerWidth - width - EDGE_GAP),
      y: Math.min(Math.max(EDGE_GAP, event.clientY - dragOffset.current.y), window.innerHeight - height - EDGE_GAP),
    });
  };

  const stopDrag = () => {
    dragOffset.current = null;
  };

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setIsOpen(false);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen]);

  return (
    <>
      {hasOpened && (
        <section
          ref={panelRef}
          role="dialog"
          aria-label="Claims assistant"
          aria-hidden={!isOpen}
          style={{
            position: "fixed",
            left: position.x,
            top: position.y,
            width: "min(380px, calc(100vw - 24px))",
            height: "min(620px, calc(100vh - 100px))",
            display: isOpen ? "grid" : "none",
            gridTemplateRows: "48px minmax(0, 1fr)",
            zIndex: 80,
            overflow: "hidden",
            border: "1px solid rgba(255,255,255,.92)",
            borderRadius: 16,
            background: "rgba(255,255,255,.96)",
            boxShadow: "0 20px 60px rgba(15,23,42,.24)",
            backdropFilter: "blur(16px)",
          }}
        >
          <header
            onPointerDown={startDrag}
            onPointerMove={movePanel}
            onPointerUp={stopDrag}
            onPointerCancel={stopDrag}
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              padding: "0 12px 0 16px",
              color: "#fff",
              background: "linear-gradient(120deg, #17633a, #14804a)",
              cursor: "grab",
              touchAction: "none",
              userSelect: "none",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 9, minWidth: 0 }}>
              <span aria-hidden="true" style={{ fontSize: 20 }}>🤖</span>
              <strong style={{ fontSize: 14, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                Claims Assistant
              </strong>
              <span aria-hidden="true" style={{ opacity: 0.75, fontSize: 16 }}>⠿</span>
            </div>
            <button
              type="button"
              aria-label="Close claims assistant"
              onClick={() => setIsOpen(false)}
              style={{
                width: 32,
                height: 32,
                border: 0,
                borderRadius: 8,
                background: "rgba(255,255,255,.16)",
                color: "white",
                fontSize: 20,
                cursor: "pointer",
              }}
            >
              ×
            </button>
          </header>
          <div style={{ minHeight: 0, overflow: "hidden" }}>
            <PolicyChatView embedded />
          </div>
        </section>
      )}

      <button
        type="button"
        aria-label={isOpen ? "Close claims assistant" : "Open claims assistant"}
        aria-expanded={isOpen}
        onClick={() => (isOpen ? setIsOpen(false) : openAssistant())}
        title="Open claims assistant"
        style={{
          position: "fixed",
          right: 24,
          bottom: 24,
          zIndex: 81,
          display: "grid",
          placeItems: "center",
          width: 60,
          height: 60,
          border: "2px solid rgba(255,255,255,.9)",
          borderRadius: "50%",
          background: "linear-gradient(135deg, #17633a, #14804a)",
          boxShadow: "0 10px 28px rgba(15,23,42,.24)",
          cursor: "pointer",
          fontSize: 28,
          transition: "transform .18s ease, box-shadow .18s ease",
        }}
      >
        <span aria-hidden="true">🤖</span>
      </button>
    </>
  );
};
