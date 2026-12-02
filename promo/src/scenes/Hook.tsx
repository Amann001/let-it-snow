import type React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { NightBg } from "../components/NightBg";
import { Snowfall } from "../components/Snowfall";
import { Words } from "../components/Kinetic";
import { auroraText, display } from "../theme";

/** "Your desktop is boring." -> flips into "Let it snow." with a burst of snow. */
export const Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const FLIP = 64;
  const strike = interpolate(frame, [36, 50], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.6, 0, 0.2, 1),
  });
  const away = interpolate(frame, [FLIP, FLIP + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.in(Easing.cubic) });
  const inP = spring({ frame: frame - FLIP - 4, fps, config: { damping: 12, stiffness: 120, mass: 0.8 } });
  const glow = interpolate(frame, [FLIP + 4, FLIP + 30, 150], [0, 1, 0.7], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill>
      <NightBg intensity={0.6 + 0.6 * glow} />
      <Snowfall count={170} seed={3} burstFrom={FLIP} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", perspective: 1400 }}>
        {/* line 1 */}
        <div
          style={{
            position: "absolute",
            rotate: `x ${-95 * away}deg`,
            opacity: 1 - away,
            transformOrigin: "50% 0%",
          }}
        >
          <Words
            text="Your desktop is boring."
            delay={2}
            stagger={5}
            style={{ fontSize: 132 }}
            wordStyle={(i) => (i === 3 ? { color: "#7E8BB0", position: "relative" } : undefined)}
          />
          <div
            style={{
              position: "absolute",
              right: 30,
              top: "52%",
              width: 400 * strike,
              height: 12,
              borderRadius: 6,
              background: "linear-gradient(90deg, #FF5C8A, #FF9A5C)",
              boxShadow: "0 0 30px rgba(255,92,138,0.8)",
            }}
          />
        </div>
        {/* line 2 */}
        <div
          style={{
            position: "absolute",
            rotate: `x ${95 * (1 - inP)}deg`,
            opacity: Math.min(1, inP * 1.5),
            transformOrigin: "50% 100%",
            scale: String(0.85 + 0.15 * inP),
            fontFamily: display,
            fontWeight: 800,
            fontSize: 230,
            letterSpacing: "-0.045em",
            filter: `drop-shadow(0 0 ${40 * glow}px rgba(92,255,200,0.55)) drop-shadow(0 0 ${90 * glow}px rgba(150,120,255,0.45))`,
          }}
        >
          <span style={auroraText}>Let it snow.</span>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
