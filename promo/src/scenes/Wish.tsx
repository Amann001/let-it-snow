import type React from "react";
import { AbsoluteFill } from "remotion";
import { Footage } from "../components/Footage";
import { Chip, Words } from "../components/Kinetic";
import { Shade } from "../components/Shade";
import { auroraText } from "../theme";

/** Continues straight out of the laptop: catch a shooting star, then meet the owl. */
export const Wish: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#050816" }}>
      <Footage
        src="footage/night.mp4"
        startSec={3.6}
        keys={[
          [0, 960, 540, 1],
          [30, 1180, 420, 1.25],
          [72, 1690, 540, 1.75],
          [120, 1700, 600, 1.85],
          [192, 1712, 690, 2.55],
        ]}
      />
      <Shade side="left" strength={0.8} />
      <AbsoluteFill style={{ padding: "0 0 170px 120px", justifyContent: "flex-end" }}>
        <Words
          text="Catch a shooting star."
          delay={4}
          stagger={4}
          out={108}
          style={{ fontSize: 110, maxWidth: 1000 }}
          wordStyle={(i) => (i >= 2 ? auroraText : undefined)}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "0 0 80px 120px", justifyContent: "flex-end", alignItems: "flex-start" }}>
        <Chip delay={26} out={104}>
          ✨ click it to make a wish
        </Chip>
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "0 0 170px 120px", justifyContent: "flex-end" }}>
        <Words
          text="The owl watches you."
          delay={116}
          stagger={4}
          style={{ fontSize: 110, maxWidth: 1000 }}
          wordStyle={(i) => (i === 1 ? auroraText : undefined)}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ padding: "0 0 80px 120px", justifyContent: "flex-end", alignItems: "flex-start" }}>
        <Chip delay={134}>🦉 its eyes follow your cursor</Chip>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
