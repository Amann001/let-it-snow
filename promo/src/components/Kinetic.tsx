import type React from "react";
import type { CSSProperties } from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { display } from "../theme";

type WordsProps = {
  readonly text: string;
  /** frame the first word starts */
  readonly delay?: number;
  /** frames between words */
  readonly stagger?: number;
  /** frame the words start leaving (optional) */
  readonly out?: number;
  readonly style?: CSSProperties;
  /** style for individual words, e.g. to colour one word */
  readonly wordStyle?: (i: number, word: string) => CSSProperties | undefined;
};

/** Words flip up into place one after another (3D), and lift away together at `out`. */
export const Words: React.FC<WordsProps> = ({ text, delay = 0, stagger = 4, out, style, wordStyle }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = text.split(" ");
  const leave =
    out === undefined
      ? 0
      : interpolate(frame, [out, out + 14], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div
      style={{
        fontFamily: display,
        fontWeight: 800,
        color: "#F4F8FF",
        letterSpacing: "-0.03em",
        lineHeight: 1.02,
        perspective: 900,
        opacity: 1 - leave,
        translate: `0 ${-40 * leave}px`,
        filter: leave > 0 ? `blur(${8 * leave}px)` : undefined,
        ...style,
      }}
    >
      {words.map((w, i) => {
        const p = spring({ frame: frame - delay - i * stagger, fps, config: { damping: 13, stiffness: 140, mass: 0.7 } });
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              marginRight: "0.24em",
              opacity: Math.min(1, p * 1.4),
              translate: `0 ${(1 - p) * 0.7}em`,
              rotate: `x ${(1 - p) * 85}deg`,
              transformOrigin: "50% 100%",
              ...wordStyle?.(i, w),
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

/** A soft glass label. */
export const Chip: React.FC<{
  readonly children: React.ReactNode;
  readonly style?: CSSProperties;
  readonly delay?: number;
  readonly out?: number;
}> = ({ children, style, delay = 0, out }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const leave =
    out === undefined ? 0 : interpolate(frame, [out, out + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const p = spring({ frame: frame - delay, fps, config: { damping: 16, stiffness: 160 } }) * (1 - leave);
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 14,
        padding: "16px 30px",
        borderRadius: 999,
        background: "rgba(10, 18, 48, 0.55)",
        border: "1.5px solid rgba(190, 225, 255, 0.28)",
        boxShadow: "0 18px 50px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.15)",
        backdropFilter: "blur(14px)",
        color: "#EAF3FF",
        fontSize: 34,
        fontWeight: 600,
        opacity: p,
        scale: String(0.8 + 0.2 * p),
        ...style,
      }}
    >
      {children}
    </div>
  );
};
