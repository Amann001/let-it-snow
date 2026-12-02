import type React from "react";
import type { CSSProperties } from "react";
import { Video } from "@remotion/media";
import { Easing, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

/** [frame, x, y, zoom]: look at (x, y) of the 1920x1080 footage, magnified by zoom. */
export type CamKey = readonly [number, number, number, number];

const ease = Easing.bezier(0.45, 0, 0.2, 1);

export const cameraAt = (frame: number, keys: readonly CamKey[]) => {
  if (keys.length === 1) {
    return { x: keys[0][1], y: keys[0][2], z: keys[0][3] };
  }
  const t = keys.map((k) => k[0]);
  const opt = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease } as const;
  return {
    x: interpolate(frame, t, keys.map((k) => k[1]), opt),
    y: interpolate(frame, t, keys.map((k) => k[2]), opt),
    z: interpolate(frame, t, keys.map((k) => k[3]), opt),
  };
};

type Props = {
  readonly src: string;
  readonly startSec: number;
  readonly keys: readonly CamKey[];
  readonly width?: number;
  readonly height?: number;
  readonly style?: CSSProperties;
  readonly videoStyle?: CSSProperties;
};

/**
 * The real app footage (rendered at 3072x1728) seen through a virtual camera that pans and zooms.
 * The video element itself is sized to the zoomed size, so close-ups stay sharp.
 */
export const Footage: React.FC<Props> = ({ src, startSec, keys, width = 1920, height = 1080, style, videoStyle }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cam = cameraAt(frame, keys);
  const z = Math.max(cam.z, width / 1920, height / 1080);
  const halfW = width / 2 / z;
  const halfH = height / 2 / z;
  const x = Math.min(Math.max(cam.x, halfW), 1920 - halfW);
  const y = Math.min(Math.max(cam.y, halfH), 1080 - halfH);
  return (
    <div style={{ position: "absolute", width, height, overflow: "hidden", ...style }}>
      <Video
        src={staticFile(src)}
        trimBefore={Math.round(startSec * fps)}
        muted
        premountFor={fps}
        objectFit="fill"
        style={{
          position: "absolute",
          left: width / 2 - x * z,
          top: height / 2 - y * z,
          width: 1920 * z,
          height: 1080 * z,
          ...videoStyle,
        }}
      />
    </div>
  );
};
