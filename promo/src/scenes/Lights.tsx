import type React from "react";
import { AbsoluteFill } from "remotion";
import { Footage } from "../components/Footage";
import { Chip, Words } from "../components/Kinetic";
import { Shade } from "../components/Shade";
import { auroraText } from "../theme";

/** Taking lights out of the gift box and hanging them on a pine. */
export const Lights: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      <Footage
        src="footage/night.mp4"
        startSec={16.1}
        keys={[
          [0, 1230, 820, 2.0],
          [60, 1260, 795, 2.2],
          [180, 1285, 775, 2.35],
        ]}
      />
      <Shade side="left" strength={0.85} />
      <AbsoluteFill style={{ padding: "0 0 170px 120px", justifyContent: "flex-end" }}>
        <Words
          text="Decorate it yourself."
          delay={4}
          stagger={4}
          style={{ fontSize: 120, maxWidth: 900 }}
          wordStyle={(i) => (i === 2 ? auroraText : undefined)}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "0 0 80px 120px", justifyContent: "flex-end", alignItems: "flex-start" }}>
        <Chip delay={30}>🎁 click a gift box, then click along a tree</Chip>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
