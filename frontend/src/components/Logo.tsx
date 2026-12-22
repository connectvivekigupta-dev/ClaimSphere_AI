import React from "react";

export const Logo: React.FC<{ size?: number }> = ({ size = 38 }) => (
  <svg width={size} height={size} viewBox="0 0 48 48" fill="none" aria-label="ClaimSphere AI Logo">
    <defs>
      <linearGradient id="csGrad" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stopColor="#2563eb" />
        <stop offset="55%" stopColor="#4f46e5" />
        <stop offset="100%" stopColor="#0d9488" />
      </linearGradient>
    </defs>
    <rect x="2" y="2" width="44" height="44" rx="14" fill="url(#csGrad)" />
    <path
      d="M24 10L35 15V23.5C35 30.2 30.3 35.8 24 38C17.7 35.8 13 30.2 13 23.5V15L24 10Z"
      fill="rgba(255,255,255,0.2)"
      stroke="#ffffff"
      strokeWidth="2.2"
      strokeLinejoin="round"
    />
    <path
      d="M19.5 24L22.7 27.2L29 20.8"
      stroke="#ffffff"
      strokeWidth="2.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
