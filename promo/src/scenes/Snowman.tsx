import type React from "react";
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { Footage } from "../components/Footage";
import { Chip, Words } from "../components/Kinetic";
import { Keycap, pressAt } from "../components/Keycap";
import { Shade } from "../components/Shade";
import { auroraText } from "../theme";

// When Alt is held in the footage (frames of this scene, footage starts at 9.55 s)
const ALT_HELD = [
  [3, 120],
  [148, 202],
  [235, 275],
] as const;

/** Rolling snowballs that grow, then stacking them into a snowman. */
export const Snowman: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const keyIn = spring({ frame: frame - 2, fps, config: { damping: 12, stiffness: 120 } });
  const pressed = pressAt(frame, ALT_HELD);
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      <Footage
        src="footage/night.mp4"
        startSec={9.55}
        keys={[
          [0, 420, 905, 1.9],
          [117, 1060, 905, 1.9],
          [150, 1080, 890, 1.95],
          [324, 1075, 860, 2.1],
        ]}
      />
      <Shade side="top" strength={0.7} />
      <AbsoluteFill style={{ padding: "90px 0 0 120px" }}>
        <Words text="Roll it." delay={4} out={138} style={{ fontSize: 150 }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "90px 0 0 120px" }}>
        <Words text="Stack it." delay={146} out={226} style={{ fontSize: 150 }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "90px 0 0 120px" }}>
        <Words
          text="Build a snowman."
          delay={232}
          stagger={5}
          style={{ fontSize: 128 }}
          wordStyle={(i) => (i === 2 ? auroraText : undefined)}
        />
      </AbsoluteFill>
      <div
        style={{
          position: "absolute",
          right: 140,
          top: 90,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 28,
          opacity: keyIn,
          translate: `0 ${(1 - keyIn) * -80}px`,
        }}
      >
        <Keycap label="Alt" pressed={pressed} size={130} />
        <Chip delay={16} style={{ fontSize: 30 }}>
          hold + move the mouse
        </Chip>
        <Chip delay={40} out={128} style={{ fontSize: 30 }}>
          ⛄ it grows as it rolls
        </Chip>
      </div>
    </AbsoluteFill>
  );
};
