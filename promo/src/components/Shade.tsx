import type React from "react";
import { AbsoluteFill } from "remotion";

/** Darkens one side of the frame so text stays readable over footage. */
export const Shade: React.FC<{ readonly side?: "left" | "bottom" | "top"; readonly strength?: number }> = ({
  side = "left",
  strength = 0.75,
}) => {
  const g =
    side === "left"
      ? `linear-gradient(90deg, rgba(3,6,20,${strength}) 0%, rgba(3,6,20,${strength * 0.55}) 32%, rgba(3,6,20,0) 60%)`
      : side === "top"
        ? `linear-gradient(180deg, rgba(3,6,20,${strength}) 0%, rgba(3,6,20,0) 45%)`
        : `linear-gradient(0deg, rgba(3,6,20,${strength}) 0%, rgba(3,6,20,0) 45%)`;
  return <AbsoluteFill style={{ background: g }} />;
};
