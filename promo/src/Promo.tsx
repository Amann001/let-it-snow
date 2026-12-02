import type React from "react";
import { Audio } from "@remotion/media";
import { TransitionSeries } from "@remotion/transitions";
import { AbsoluteFill, useVideoConfig } from "remotion";
import { Flash } from "./components/Flash";
import { Cta } from "./scenes/Cta";
import { DayNight } from "./scenes/DayNight";
import { Hook } from "./scenes/Hook";
import { Laptop } from "./scenes/Laptop";
import { Lights } from "./scenes/Lights";
import { Never } from "./scenes/Never";
import { Snowman } from "./scenes/Snowman";
import { Wildlife } from "./scenes/Wildlife";
import { Wish } from "./scenes/Wish";
import { sans } from "./theme";

const SFX = "https://remotion.media/";

/** The 30-second Let It Snow promo. */
export const Promo: React.FC = () => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ fontFamily: sans, backgroundColor: "#050816" }}>
      <TransitionSeries>
        <TransitionSeries.Sequence name="Hook" durationInFrames={150} premountFor={fps}>
          <Hook />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={16} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="3D laptop" durationInFrames={216} premountFor={fps}>
          <Laptop />
        </TransitionSeries.Sequence>
        <TransitionSeries.Sequence name="Shooting star + owl" durationInFrames={198} premountFor={fps}>
          <Wish />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={14} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Wildlife" durationInFrames={180} premountFor={fps}>
          <Wildlife />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={14} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Build a snowman" durationInFrames={324} premountFor={fps}>
          <Snowman />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={14} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Tree lights" durationInFrames={180} premountFor={fps}>
          <Lights />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={14} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Day and night" durationInFrames={156} premountFor={fps}>
          <DayNight />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={14} premountFor={fps}>
          <Flash />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Never in your way" durationInFrames={216} premountFor={fps}>
          <Never />
        </TransitionSeries.Sequence>
        <TransitionSeries.Overlay durationInFrames={20} premountFor={fps}>
          <Flash color="190, 255, 230" />
        </TransitionSeries.Overlay>
        <TransitionSeries.Sequence name="Call to action" durationInFrames={180} premountFor={fps}>
          <Cta />
        </TransitionSeries.Sequence>
      </TransitionSeries>

      {/* sound effects, timed to the action */}
      <Audio name="flip" src={`${SFX}whip.wav`} from={62} volume={0.45} premountFor={fps} />
      <Audio name="whoosh 1" src={`${SFX}whoosh.wav`} from={146} volume={0.3} premountFor={fps} />
      <Audio name="fly in" src={`${SFX}whoosh.wav`} from={276} volume={0.4} premountFor={fps} />
      <Audio name="star click" src={`${SFX}mouse-click.wav`} from={436} volume={0.5} premountFor={fps} />
      <Audio name="wish" src={`${SFX}ding.wav`} from={438} volume={0.45} premountFor={fps} />
      <Audio name="whoosh 2" src={`${SFX}whoosh.wav`} from={560} volume={0.3} premountFor={fps} />
      <Audio name="whoosh 3" src={`${SFX}whoosh.wav`} from={740} volume={0.3} premountFor={fps} />
      <Audio name="alt 1" src={`${SFX}switch.wav`} from={746} volume={0.5} premountFor={fps} />
      <Audio name="alt 2" src={`${SFX}switch.wav`} from={891} volume={0.5} premountFor={fps} />
      <Audio name="alt 3" src={`${SFX}switch.wav`} from={978} volume={0.5} premountFor={fps} />
      <Audio name="whoosh 4" src={`${SFX}whoosh.wav`} from={1064} volume={0.3} premountFor={fps} />
      <Audio name="gift box" src={`${SFX}mouse-click.wav`} from={1080} volume={0.45} premountFor={fps} />
      <Audio name="light 1" src={`${SFX}mouse-click.wav`} from={1099} volume={0.35} premountFor={fps} />
      <Audio name="light 2" src={`${SFX}mouse-click.wav`} from={1120} volume={0.35} premountFor={fps} />
      <Audio name="light 3" src={`${SFX}mouse-click.wav`} from={1142} volume={0.35} premountFor={fps} />
      <Audio name="light 4" src={`${SFX}mouse-click.wav`} from={1164} volume={0.35} premountFor={fps} />
      <Audio name="light 5" src={`${SFX}mouse-click.wav`} from={1185} volume={0.35} premountFor={fps} />
      <Audio name="light 6" src={`${SFX}mouse-click.wav`} from={1207} volume={0.35} premountFor={fps} />
      <Audio name="lights done" src={`${SFX}ding.wav`} from={1240} volume={0.3} premountFor={fps} />
      <Audio name="whoosh 5" src={`${SFX}whoosh.wav`} from={1244} volume={0.3} premountFor={fps} />
      <Audio name="day" src={`${SFX}whip.wav`} from={1287} volume={0.22} premountFor={fps} />
      <Audio name="dusk" src={`${SFX}whip.wav`} from={1326} volume={0.22} premountFor={fps} />
      <Audio name="night" src={`${SFX}whip.wav`} from={1365} volume={0.22} premountFor={fps} />
      <Audio name="whoosh 6" src={`${SFX}whoosh.wav`} from={1400} volume={0.3} premountFor={fps} />
      <Audio name="plow click" src={`${SFX}mouse-click.wav`} from={1407} volume={0.45} premountFor={fps} />
      <Audio name="window" src={`${SFX}whoosh.wav`} from={1508} volume={0.35} premountFor={fps} />
      <Audio name="finale" src={`${SFX}whoosh.wav`} from={1614} volume={0.4} premountFor={fps} />
      <Audio name="title" src={`${SFX}ding.wav`} from={1640} volume={0.4} premountFor={fps} />
    </AbsoluteFill>
  );
};
