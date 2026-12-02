import type React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

/** A quick bright bloom at a cut. */
export const Flash: React.FC<{ readonly color?: string }> = ({ color = "220, 240, 255" }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const mid = durationInFrames / 2;
  const a = interpolate(frame, [0, mid, durationInFrames], [0, 0.85, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse at center, rgba(${color},${a}) 0%, rgba(${color},${a * 0.5}) 45%, rgba(${color},0) 80%)`,
        mixBlendMode: "screen",
      }}
    />
  );
};
