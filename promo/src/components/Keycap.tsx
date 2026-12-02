import type React from "react";
import { interpolate } from "remotion";
import { mono } from "../theme";

/** How far a key is pressed (0..1) at `frame`, given [down, up] frame intervals. */
export const pressAt = (frame: number, intervals: ReadonlyArray<readonly [number, number]>) => {
  let v = 0;
  for (const [a, b] of intervals) {
    v = Math.max(
      v,
      interpolate(frame, [a - 3, a + 2, b, b + 5], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    );
  }
  return v;
};

/** A chunky 3D keyboard key that physically presses down. */
export const Keycap: React.FC<{ readonly label: string; readonly pressed: number; readonly size?: number; readonly glow?: string }> = ({
  label,
  pressed,
  size = 150,
  glow = "#7CFFC4",
}) => {
  const depth = 22 - 16 * pressed;
  return (
    <div style={{ position: "relative", width: size * 1.55, height: size + 26, perspective: 700 }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          rotate: "x 24deg",
          transformOrigin: "50% 100%",
        }}
      >
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 16 * pressed,
            width: size * 1.55,
            height: size,
            borderRadius: size * 0.2,
            background: "linear-gradient(180deg, #FFFFFF 0%, #E3ECFF 55%, #C7D5F3 100%)",
            boxShadow: [
              `0 ${depth}px 0 #8496C4`,
              `0 ${depth + 10}px 40px rgba(0,0,0,0.45)`,
              `0 0 ${60 * pressed}px ${glow}`,
              "inset 0 -6px 0 rgba(120,140,190,0.35)",
              "inset 0 3px 0 rgba(255,255,255,0.9)",
            ].join(", "),
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: mono,
            fontWeight: 700,
            fontSize: size * 0.36,
            color: "#1B2950",
          }}
        >
          {label}
        </div>
      </div>
    </div>
  );
};
