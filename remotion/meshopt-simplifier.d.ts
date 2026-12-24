// The part of meshoptimizer's simplifier used here; three.js ships the module without types.
declare module "three/examples/jsm/libs/meshopt_simplifier.module.js" {
  export const MeshoptSimplifier: {
    supported: boolean;
    ready: Promise<void>;
    simplifyWithAttributes(
      indices: Uint32Array, positions: Float32Array, positionStride: number, attributes: Float32Array, attributeStride: number,
      attributeWeights: number[], vertexLock: Uint8Array | null, targetIndexCount: number, targetError: number, flags?: ("LockBorder" | "Sparse" | "ErrorAbsolute" | "Prune")[],
    ): [Uint32Array, number];
    /** Renumbers `indices` in place; returns old vertex -> new vertex (0xffffffff: unused) and the number of vertices used. */
    compactMesh(indices: Uint32Array): [Uint32Array, number];
  };
}
