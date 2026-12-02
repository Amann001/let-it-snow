import type React from "react";
import { ThreeCanvas } from "@remotion/three";
import { spring, useCurrentFrame, useVideoConfig } from "remotion";

const Ice: React.FC = () => (
  <meshPhysicalMaterial
    color="#EAF7FF"
    metalness={0.15}
    roughness={0.12}
    clearcoat={1}
    clearcoatRoughness={0.1}
    emissive="#2E9BFF"
    emissiveIntensity={0.35}
  />
);

const Arm: React.FC<{ readonly angle: number }> = ({ angle }) => (
  <group rotation={[0, 0, angle]}>
    <mesh position={[0, 1.05, 0]}>
      <boxGeometry args={[0.17, 2.1, 0.17]} />
      <Ice />
    </mesh>
    {[0.95, 1.5].map((y, i) => (
      <group key={i} position={[0, y, 0]}>
        {[-1, 1].map((s) => (
          <mesh key={s} position={[s * 0.22, 0.16, 0]} rotation={[0, 0, -s * 0.8]}>
            <boxGeometry args={[0.12, i === 0 ? 0.62 : 0.44, 0.12]} />
            <Ice />
          </mesh>
        ))}
      </group>
    ))}
    <mesh position={[0, 2.12, 0]}>
      <octahedronGeometry args={[0.15]} />
      <Ice />
    </mesh>
  </group>
);

/** A glossy ice snowflake spinning in 3D, lit with aurora colours. */
export const Snowflake3D: React.FC<{ readonly size: number; readonly delay?: number }> = ({ size, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame: frame - delay, fps, config: { damping: 11, stiffness: 90 } });
  const t = frame / fps;
  return (
    <ThreeCanvas width={size} height={size} camera={{ position: [0, 0, 7.2], fov: 45 }}>
      <ambientLight intensity={0.55} />
      <directionalLight position={[3, 4, 6]} intensity={2.2} />
      <pointLight position={[-4, 2, 3]} intensity={60} color="#7CFFC4" />
      <pointLight position={[4, -2, 3]} intensity={60} color="#B48CFF" />
      <group
        scale={0.2 + 0.8 * enter}
        rotation={[0.35 * Math.sin(t * 1.3), t * 1.6 + (1 - enter) * 4, (1 - enter) * -1.2]}
      >
        {[0, 1, 2, 3, 4, 5].map((k) => (
          <Arm key={k} angle={(k * Math.PI) / 3} />
        ))}
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.42, 0.42, 0.22, 6]} />
          <Ice />
        </mesh>
      </group>
    </ThreeCanvas>
  );
};
