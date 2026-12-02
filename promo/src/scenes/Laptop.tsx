import type React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { NightBg } from "../components/NightBg";
import { Snowfall } from "../components/Snowfall";
import { Footage } from "../components/Footage";
import { Words } from "../components/Kinetic";
import { sans } from "../theme";

const SW = 1600; // screen (footage) size inside the laptop
const SH = 900;
const BEZEL = 26;

/** A 3D laptop swings in, then the camera flies into its screen. */
export const Laptop: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 70, mass: 1 } });
  const fly = interpolate(frame, [durationInFrames - 92, durationInFrames - 4], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.25, 1),
  });
  const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
  const sway = Math.sin(frame / 40) * 3 * (1 - fly);
  const rotX = lerp(lerp(38, 16, enter), 0, fly);
  const rotY = lerp(lerp(-46, -22, enter), 0, fly) + sway;
  const scale = lerp(lerp(0.36, 0.56, enter), SW === 1600 ? 1920 / SW : 1, fly);
  const lift = lerp(lerp(420, 150, enter), 0, fly);
  const headline = 1 - interpolate(fly, [0, 0.35], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <NightBg />
      <Snowfall count={90} seed={11} opacity={0.7 * (1 - fly)} />
      {/* soft reflection on the "floor" */}
      <AbsoluteFill
        style={{
          background: "radial-gradient(700px 120px at 960px 1010px, rgba(79,216,255,0.28), rgba(79,216,255,0) 70%)",
          opacity: 1 - fly,
        }}
      />
      <AbsoluteFill style={{ perspective: 2600, perspectiveOrigin: "50% 40%" }}>
        <div
          style={{
            position: "absolute",
            inset: 0,
            transformStyle: "preserve-3d",
            translate: `0 ${lift}px`,
            rotate: `x ${rotX}deg`,
            scale: String(scale),
          }}
        >
          <div style={{ position: "absolute", inset: 0, transformStyle: "preserve-3d", rotate: `y ${rotY}deg` }}>
            {/* keyboard deck, hinged at the bottom of the screen */}
            <div
              style={{
                position: "absolute",
                left: 960 - 880,
                top: 540 + SH / 2 + BEZEL,
                width: 1760,
                height: 1040,
                transformOrigin: "50% 0%",
                rotate: "x 60deg", // lid opened to ~120 degrees, so the keyboard faces the camera
                borderRadius: "0 0 44px 44px",
                background: "linear-gradient(180deg, #2A3150 0%, #141A2E 100%)",
                boxShadow: "inset 0 2px 0 rgba(255,255,255,0.12)",
              }}
            >
              <div
                style={{
                  position: "absolute",
                  left: 140,
                  top: 70,
                  right: 140,
                  height: 520,
                  borderRadius: 18,
                  background:
                    "repeating-linear-gradient(90deg, #0B0F1D 0 92px, transparent 92px 104px), repeating-linear-gradient(180deg, #0B0F1D 0 86px, transparent 86px 102px)",
                  opacity: 0.85,
                }}
              />
              <div
                style={{
                  position: "absolute",
                  left: 640,
                  top: 640,
                  width: 480,
                  height: 300,
                  borderRadius: 22,
                  background: "rgba(10,14,28,0.7)",
                  border: "2px solid rgba(255,255,255,0.06)",
                }}
              />
            </div>
            {/* screen */}
            <div
              style={{
                position: "absolute",
                left: 960 - SW / 2 - BEZEL,
                top: 540 - SH / 2 - BEZEL,
                width: SW + 2 * BEZEL,
                height: SH + 2 * BEZEL,
                borderRadius: 34,
                background: "linear-gradient(180deg, #161B2E, #0A0D18)",
                border: "2px solid #2B3458",
                boxShadow: `0 0 ${140 * (1 - fly)}px rgba(79,216,255,0.35), 0 60px 120px rgba(0,0,0,0.6)`,
              }}
            >
              <Footage
                src="footage/night.mp4"
                startSec={0}
                width={SW}
                height={SH}
                keys={[[0, 960, 540, SW / 1920]]}
                style={{ left: BEZEL, top: BEZEL, borderRadius: 8 }}
              />
              {/* glass glare */}
              <div
                style={{
                  position: "absolute",
                  left: BEZEL,
                  top: BEZEL,
                  width: SW,
                  height: SH,
                  borderRadius: 8,
                  background: "linear-gradient(120deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 38%)",
                  opacity: 1 - fly,
                }}
              />
            </div>
          </div>
        </div>
      </AbsoluteFill>
      {/* headline */}
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 70, opacity: headline }}>
        <Words text="A living winter desktop" delay={14} stagger={5} style={{ fontSize: 104, textAlign: "center" }} />
        <div
          style={{
            marginTop: 14,
            fontFamily: sans,
            fontWeight: 600,
            fontSize: 40,
            letterSpacing: "0.32em",
            color: "#A9BCE3",
            opacity: interpolate(frame, [40, 60], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
          }}
        >
          FOR WINDOWS
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
