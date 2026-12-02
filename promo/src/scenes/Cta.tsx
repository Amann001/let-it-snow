import type React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Footage } from "../components/Footage";
import { Snowfall } from "../components/Snowfall";
import { Snowflake3D } from "../components/Snowflake3D";
import { Words } from "../components/Kinetic";
import { auroraText, sans } from "../theme";

/** The ending: a 3D ice snowflake, the name, and the download button. */
export const Cta: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const btn = spring({ frame: frame - 54, fps, config: { damping: 12, stiffness: 120 } });
  const shine = interpolate((frame - 70) % 70, [0, 40], [-0.3, 1.3], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const glow = 0.6 + 0.4 * Math.sin(frame / 9);
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      <Footage
        src="footage/night.mp4"
        startSec={26.4}
        keys={[
          [0, 960, 540, 1.06],
          [180, 960, 520, 1.16],
        ]}
        videoStyle={{ filter: "blur(7px) brightness(0.5) saturate(1.2)" }}
      />
      <AbsoluteFill
        style={{
          background: "radial-gradient(1100px 700px at 50% 45%, rgba(5,8,22,0.1) 0%, rgba(5,8,22,0.75) 100%)",
        }}
      />
      <Snowfall count={110} seed={5} opacity={0.85} />
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 40 }}>
        <Snowflake3D size={400} delay={0} />
      </AbsoluteFill>
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 420 }}>
        <div style={{ filter: `drop-shadow(0 0 ${50 * glow}px rgba(92,255,200,0.45))` }}>
          <Words
            text="Let It Snow"
            delay={14}
            stagger={6}
            style={{ fontSize: 196, letterSpacing: "-0.05em" }}
            wordStyle={() => auroraText}
          />
        </div>
        <div
          style={{
            marginTop: 6,
            fontFamily: sans,
            fontSize: 44,
            fontWeight: 600,
            color: "#CFE0FF",
            opacity: interpolate(frame, [34, 50], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
          }}
        >
          A living winter desktop for Windows
        </div>
        <div
          style={{
            marginTop: 54,
            position: "relative",
            overflow: "hidden",
            padding: "26px 56px",
            borderRadius: 999,
            background: "linear-gradient(100deg, #7CFFC4 0%, #4FD8FF 55%, #9C8CFF 100%)",
            color: "#06122E",
            fontFamily: sans,
            fontSize: 44,
            fontWeight: 700,
            boxShadow: `0 20px 60px rgba(79,216,255,${0.35 + 0.25 * glow}), inset 0 2px 0 rgba(255,255,255,0.5)`,
            scale: String(0.6 + 0.4 * btn),
            opacity: btn,
          }}
        >
          ⬇&nbsp;&nbsp;Download free&nbsp;&nbsp;·&nbsp;&nbsp;LetItSnow.exe
          <div
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              left: `${shine * 100}%`,
              width: 140,
              translate: "-50% 0",
              background: "linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.7) 50%, rgba(255,255,255,0) 100%)",
            }}
          />
        </div>
        <div
          style={{
            marginTop: 34,
            fontFamily: sans,
            fontSize: 28,
            color: "#8FA6D6",
            letterSpacing: "0.08em",
            opacity: interpolate(frame, [80, 100], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
          }}
        >
          Built with Python · PyQt6 · NumPy
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
