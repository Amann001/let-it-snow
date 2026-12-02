import { Composition, Folder } from "remotion";
import { Promo } from "./Promo";
import { Cta } from "./scenes/Cta";
import { DayNight } from "./scenes/DayNight";
import { Hook } from "./scenes/Hook";
import { Laptop } from "./scenes/Laptop";
import { Lights } from "./scenes/Lights";
import { Never } from "./scenes/Never";
import { Snowman } from "./scenes/Snowman";
import { Wildlife } from "./scenes/Wildlife";
import { Wish } from "./scenes/Wish";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition id="Promo" component={Promo} durationInFrames={1800} fps={60} width={1920} height={1080} />
      <Folder name="Scenes">
        <Composition id="Hook" component={Hook} durationInFrames={150} fps={60} width={1920} height={1080} />
        <Composition id="Laptop" component={Laptop} durationInFrames={216} fps={60} width={1920} height={1080} />
        <Composition id="Wish" component={Wish} durationInFrames={198} fps={60} width={1920} height={1080} />
        <Composition id="Wildlife" component={Wildlife} durationInFrames={180} fps={60} width={1920} height={1080} />
        <Composition id="Snowman" component={Snowman} durationInFrames={324} fps={60} width={1920} height={1080} />
        <Composition id="Lights" component={Lights} durationInFrames={180} fps={60} width={1920} height={1080} />
        <Composition id="DayNight" component={DayNight} durationInFrames={156} fps={60} width={1920} height={1080} />
        <Composition id="Never" component={Never} durationInFrames={216} fps={60} width={1920} height={1080} />
        <Composition id="Cta" component={Cta} durationInFrames={180} fps={60} width={1920} height={1080} />
      </Folder>
    </>
  );
};
