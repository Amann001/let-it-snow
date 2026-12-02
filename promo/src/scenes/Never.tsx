import type React from "react";
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Footage } from "../components/Footage";
import { Chip, Words } from "../components/Kinetic";
import { Shade } from "../components/Shade";
import { auroraText, display } from "../theme";

const WIN = 104; // the app window arrives

/** The snow plow, then: an app opens and the snow politely disappears. */
export const Never: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const win = spring({ frame: frame - WIN, fps, config: { damping: 15, stiffness: 95 } });
  const hide = interpolate(frame, [WIN + 18, WIN + 44], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      <Footage
        src="footage/night.mp4"
        startSec={21.7}
        keys={[
          [0, 1720, 930, 2.1],
          [92, 1470, 940, 2.0],
          [WIN + 14, 960, 540, 1],
        ]}
      />
      {/* with an app open, the snow and everything on it fade away */}
      <AbsoluteFill style={{ opacity: hide }}>
        <Img src={staticFile("footage/wp_night.png")} style={{ width: 1920, height: 1080 }} />
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 1020,
            width: 1920,
            height: 60,
            background: "linear-gradient(180deg, rgba(22,26,46,0.94), rgba(12,14,28,0.97))",
            borderTop: "1px solid rgba(255,255,255,0.11)",
          }}
        />
      </AbsoluteFill>
      <Shade side={frame < WIN ? "top" : "left"} strength={0.8} />
      {/* part 1: the plow */}
      <AbsoluteFill style={{ padding: "90px 0 0 120px" }}>
        <Words text="Too much snow?" delay={2} out={92} style={{ fontSize: 120 }} />
        <Words
          text="Call the plow."
          delay={18}
          out={92}
          style={{ fontSize: 120 }}
          wordStyle={(i) => (i === 2 ? auroraText : undefined)}
        />
      </AbsoluteFill>
      {/* part 2: the app window */}
      <div
        style={{
          position: "absolute",
          left: 880,
          top: 250,
          width: 920,
          height: 600,
          borderRadius: 26,
          background: "linear-gradient(180deg, rgba(246,249,255,0.97), rgba(226,234,250,0.97))",
          boxShadow: "0 60px 140px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.4)",
          translate: `0 ${(1 - win) * 900}px`,
          rotate: `x ${(1 - win) * 18}deg`,
          opacity: win > 0.01 ? 1 : 0,
          overflow: "hidden",
        }}
      >
        <div style={{ height: 64, display: "flex", alignItems: "center", gap: 12, padding: "0 24px", background: "rgba(200,212,236,0.6)" }}>
          {["#FF6B6B", "#FFC24B", "#3DD68C"].map((c) => (
            <div key={c} style={{ width: 18, height: 18, borderRadius: 9, background: c }} />
          ))}
          <div style={{ marginLeft: 20, fontSize: 24, fontWeight: 600, color: "#4A5A80" }}>Your work</div>
        </div>
        <div style={{ padding: 44, display: "flex", flexDirection: "column", gap: 22 }}>
          {[0.82, 0.64, 0.9, 0.48, 0.72, 0.58].map((w, i) => (
            <div
              key={i}
              style={{
                height: 26,
                borderRadius: 13,
                background: i === 0 ? "#AFC0E4" : "#CBD7EF",
                width: `${100 * w * interpolate(frame, [WIN + 14 + i * 6, WIN + 40 + i * 6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}%`,
              }}
            />
          ))}
        </div>
      </div>
      <AbsoluteFill style={{ padding: "250px 0 0 120px" }}>
        <Words text="Hides the moment" delay={WIN + 4} stagger={4} style={{ fontSize: 92, maxWidth: 720 }} />
        <Words
          text="you start working."
          delay={WIN + 14}
          stagger={4}
          style={{ fontSize: 92, maxWidth: 720 }}
          wordStyle={(i) => (i === 2 ? auroraText : undefined)}
        />
        <div style={{ display: "flex", flexDirection: "column", gap: 18, marginTop: 44, alignItems: "flex-start" }}>
          <Chip delay={150} style={{ fontSize: 32 }}>
            <span style={{ fontFamily: display, fontWeight: 800, fontSize: 40 }}>~1%</span> CPU on the desktop
          </Chip>
          <Chip delay={160} style={{ fontSize: 32 }}>
            <span style={{ fontFamily: display, fontWeight: 800, fontSize: 40 }}>0%</span> while you work
          </Chip>
          <Chip delay={170} style={{ fontSize: 32 }}>
            no install, one .exe
          </Chip>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
