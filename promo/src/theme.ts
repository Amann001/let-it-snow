import type { CSSProperties } from "react";
import { loadFont as loadDisplay } from "@remotion/google-fonts/BricolageGrotesque";
import { loadFont as loadSans } from "@remotion/google-fonts/Inter";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";

export const display = loadDisplay("normal", { weights: ["600", "800"], subsets: ["latin"] }).fontFamily;
export const sans = loadSans("normal", { weights: ["400", "600", "700"], subsets: ["latin"] }).fontFamily;
export const mono = loadMono("normal", { weights: ["700"], subsets: ["latin"] }).fontFamily;

export const C = {
  bg: "#050816",
  bg2: "#0B1233",
  ink: "#F4F8FF",
  dim: "#A9BCE3",
  mint: "#7CFFC4",
  cyan: "#4FD8FF",
  violet: "#B48CFF",
  warm: "#FFC870",
};

export const auroraText: CSSProperties = {
  backgroundImage: "linear-gradient(100deg, #7CFFC4 0%, #4FD8FF 45%, #B48CFF 100%)",
  WebkitBackgroundClip: "text",
  backgroundClip: "text",
  color: "transparent",
};

// Where the scenes cut (frames at 60 fps); the main video and its sound effects share these.
export const SCENES = {
  hook: 150,
  laptop: 216,
  wish: 198,
  wildlife: 180,
  snowman: 324,
  lights: 180,
  daynight: 156,
  never: 216,
  cta: 180,
} as const;
