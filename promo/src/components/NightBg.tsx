import type React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

/** Deep night sky with slowly drifting aurora glows. */
export const NightBg: React.FC<{ readonly intensity?: number }> = ({ intensity = 1 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const blob = (x: number, y: number, r: number, c: string, a: number) =>
    `radial-gradient(${r}px ${r * 0.55}px at ${x}px ${y}px, rgba(${c},${a * intensity}) 0%, rgba(${c},0) 70%)`;
  return (
    <AbsoluteFill
      style={{
        background: [
          blob(560 + 120 * Math.sin(t * 0.5), 260 + 40 * Math.sin(t * 0.7), 900, "92,255,180", 0.22),
          blob(1350 + 140 * Math.sin(t * 0.4 + 2), 210 + 50 * Math.cos(t * 0.6), 1000, "180,140,255", 0.2),
          blob(980 + 200 * Math.sin(t * 0.3 + 4), 420, 1200, "79,216,255", 0.12),
          "linear-gradient(180deg, #03050F 0%, #071033 55%, #0B1446 100%)",
        ].join(", "),
      }}
    />
  );
};
