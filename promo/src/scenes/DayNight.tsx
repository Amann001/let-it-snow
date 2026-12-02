import type React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Footage } from "../components/Footage";
import { Words } from "../components/Kinetic";
import { Shade } from "../components/Shade";
import { auroraText, mono } from "../theme";

const PHASES = [
  { src: "footage/dawn.mp4", start: 0.6, sun: [1480, 610], time: "6:50 AM", name: "Dawn", color: "#FFB3A0" },
  { src: "footage/day.mp4", start: 0.6, sun: [1610, 170], time: "12:00 PM", name: "Day", color: "#9CD8FF" },
  { src: "footage/dusk.mp4", start: 0.6, sun: [1480, 614], time: "5:20 PM", name: "Dusk", color: "#FFB070" },
  { src: "footage/night.mp4", start: 25.2, sun: [1610, 170], time: "9:00 PM", name: "Night", color: "#9DFFD2" },
] as const;

/** Dawn -> day -> dusk -> night, each revealed in a circle growing out of the sun (or moon). */
export const DayNight: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const seg = Math.floor(durationInFrames / PHASES.length);
  const current = Math.min(PHASES.length - 1, Math.floor(frame / seg));
  const flip = spring({ frame: frame - current * seg, fps, config: { damping: 14, stiffness: 160 } });
  const p = PHASES[current];
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      {PHASES.map((ph, k) => {
        const r = interpolate(frame, [k * seg, k * seg + 26], [k === 0 ? 2400 : 0, 2400], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.55, 0, 0.2, 1),
        });
        return (
          <Footage
            key={ph.name}
            src={ph.src}
            startSec={ph.start}
            keys={[
              [0, 960, 540, 1.1],
              [durationInFrames, 960, 520, 1.2],
            ]}
            style={{ clipPath: `circle(${r}px at ${ph.sun[0]}px ${ph.sun[1]}px)` }}
          />
        );
      })}
      <Shade side="bottom" strength={0.85} />
      {/* clock */}
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 70 }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 26,
            padding: "18px 38px",
            borderRadius: 999,
            background: "rgba(10,18,48,0.55)",
            border: "1.5px solid rgba(190,225,255,0.3)",
            backdropFilter: "blur(14px)",
            boxShadow: "0 20px 60px rgba(0,0,0,0.4)",
          }}
        >
          <div style={{ width: 22, height: 22, borderRadius: 11, background: p.color, boxShadow: `0 0 24px ${p.color}` }} />
          <div
            style={{
              fontFamily: mono,
              fontWeight: 700,
              fontSize: 52,
              color: "#F4F8FF",
              rotate: `x ${(1 - flip) * 90}deg`,
              opacity: flip,
              minWidth: 300,
            }}
          >
            {p.time}
          </div>
          <div style={{ fontSize: 40, fontWeight: 700, color: p.color, opacity: flip, minWidth: 140 }}>{p.name}</div>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-end", paddingBottom: 90 }}>
        <Words
          text="Follows your real sunrise and sunset."
          delay={6}
          stagger={4}
          style={{ fontSize: 96, textAlign: "center" }}
          wordStyle={(i) => (i === 3 || i === 5 ? auroraText : undefined)}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
