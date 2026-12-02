import type React from "react";
import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

const rng = (seed: number) => () => {
  seed |= 0;
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

type Props = {
  readonly count?: number;
  readonly seed?: number;
  readonly opacity?: number;
  readonly speed?: number;
  /** extra push towards the viewer: flakes drift outward from the centre (for a "burst") */
  readonly burstFrom?: number;
};

/** Depth-layered snowfall: small slow blurry flakes far away, big fast crisp ones close up. */
export const Snowfall: React.FC<Props> = ({ count = 140, seed = 7, opacity = 1, speed = 1, burstFrom }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const flakes = useMemo(() => {
    const r = rng(seed);
    return Array.from({ length: count }, () => {
      const depth = r() ** 1.4;
      return {
        x: r() * width,
        y: r() * (height + 80),
        depth,
        size: 2 + depth * 9,
        fall: (40 + depth * 150) * (0.8 + r() * 0.4),
        sway: 8 + depth * 26,
        phase: r() * Math.PI * 2,
        dir: r() * Math.PI * 2,
      };
    });
  }, [count, seed, width, height]);
  const t = (frame / fps) * speed;
  return (
    <AbsoluteFill style={{ opacity, pointerEvents: "none" }}>
      {flakes.map((f, i) => {
        let x = f.x + Math.sin(t * 0.9 + f.phase) * f.sway;
        let y = ((f.y + t * f.fall) % (height + 80)) - 40;
        let s = f.size;
        if (burstFrom !== undefined && frame >= burstFrom) {
          // snow bursts outward, then settles back into falling
          const b = (frame - burstFrom) / fps;
          const push = (900 * (0.3 + f.depth)) * Math.exp(-b * 2.6) * b;
          x += Math.cos(f.dir) * push;
          y += Math.sin(f.dir) * push;
          s *= 1 + 0.8 * Math.exp(-b * 3);
        }
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: s,
              height: s,
              borderRadius: "50%",
              background: "radial-gradient(circle, rgba(255,255,255,1) 0%, rgba(235,245,255,0.85) 45%, rgba(220,235,255,0) 72%)",
              opacity: 0.35 + f.depth * 0.65,
              filter: f.depth < 0.25 ? "blur(1.5px)" : undefined,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};
