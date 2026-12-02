import type React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Footage, type CamKey } from "../components/Footage";
import { Chip, Words } from "../components/Kinetic";
import { NightBg } from "../components/NightBg";
import { Snowfall } from "../components/Snowfall";
import { auroraText } from "../theme";

const CW = 470;
const CH = 600;

const Card: React.FC<{
  readonly i: number;
  readonly startSec: number;
  readonly keys: readonly CamKey[];
  readonly label: string;
}> = ({ i, startSec, keys, label }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - 8 - i * 7, fps, config: { damping: 14, stiffness: 90 } });
  const float = Math.sin((frame + i * 25) / 22) * 8;
  const x = 960 + (i - 1) * (CW + 56) - CW / 2;
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: 330,
        width: CW,
        height: CH,
        translate: `0 ${(1 - p) * 260 + float}px`,
        rotate: `y ${(1 - p) * (i - 1 || 1) * -55}deg`,
        opacity: Math.min(1, p * 1.3),
        transformStyle: "preserve-3d",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: 34,
          overflow: "hidden",
          border: "2px solid rgba(190,225,255,0.3)",
          boxShadow: "0 40px 90px rgba(0,0,0,0.55), 0 0 60px rgba(79,216,255,0.18)",
        }}
      >
        <Footage src="footage/night.mp4" startSec={startSec} keys={keys} width={CW} height={CH} />
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(180deg, rgba(5,8,22,0) 60%, rgba(5,8,22,0.75) 100%)",
          }}
        />
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 26, display: "flex", justifyContent: "center" }}>
        <Chip delay={22 + i * 7} style={{ fontSize: 30, padding: "12px 24px" }}>
          {label}
        </Chip>
      </div>
    </div>
  );
};

/** Three living cards: the deer, the rabbit and the fox reacting to the cursor. */
export const Wildlife: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ perspective: 1800 }}>
      <NightBg />
      <Snowfall count={80} seed={21} opacity={0.6} />
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 92 }}>
        <Words
          text="They notice you."
          delay={2}
          stagger={5}
          style={{ fontSize: 116 }}
          wordStyle={(i) => (i === 1 ? auroraText : undefined)}
        />
        <div
          style={{
            marginTop: 8,
            fontSize: 36,
            color: "#A9BCE3",
            fontWeight: 600,
            opacity: interpolate(frame, [24, 40], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
          }}
        >
          Move your cursor near them and they run.
        </div>
      </AbsoluteFill>
      <Card
        i={0}
        startSec={7.55}
        label="🦌 the deer leaps away"
        keys={[
          [0, 850, 770, 2.3],
          [60, 800, 770, 2.3],
          [180, 680, 770, 2.3],
        ]}
      />
      <Card
        i={1}
        startSec={8.4}
        label="🐇 the rabbit dashes off"
        keys={[
          [0, 585, 930, 2.4],
          [40, 560, 930, 2.4],
          [100, 370, 930, 2.4],
          [180, 150, 930, 2.4],
        ]}
      />
      <Card
        i={2}
        startSec={3.8}
        label="🦊 the fox trots by"
        keys={[
          [0, 480, 880, 2.4],
          [180, 640, 880, 2.4],
        ]}
      />
    </AbsoluteFill>
  );
};
