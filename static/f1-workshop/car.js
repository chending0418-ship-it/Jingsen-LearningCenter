"use strict";
function decodeLocalAsset(text) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text);
  const binary = atob(text),
    bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}
async function buildCar() {
  const bytes = decodeLocalAsset(window.RB22_DATA);
  delete window.RB22_DATA;
  // Same glTF, including the exact mesh, texture bytes and part metadata.
  // Keep script assets for offline file:// use without a server or a fetch.
  const raw = fzstd.decompress(bytes);
  const model = raw.byteLength === raw.buffer.byteLength
    ? raw.buffer
    : raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength);
  const gltf = await new THREE.GLTFLoader().parseAsync(model, "");
  // The source points towards +Z. The viewer uses -X forward, +Z driver's left.
  gltf.scene.rotation.y = -Math.PI / 2;
  gltf.scene.updateMatrixWorld(true);
  const root = new THREE.Group(),
    parts = [];
  const axes = {
    aero: "空气动力",
    body: "车身外壳",
    cockpit: "驾驶座舱",
    wheels: "车轮制动",
    suspension: "悬挂连杆",
  };
  for (const assembly of gltf.scene.children) {
    const info = assembly.userData.part,
      group = new THREE.Group(),
      meshes = [];
    assembly.traverse((o) => {
      if (o.isMesh) meshes.push(o);
    });
    for (const o of meshes) {
      o.geometry.applyMatrix4(o.matrixWorld);
      o.geometry.computeBoundingBox();
      o.geometry.computeBoundingSphere();
      o.position.set(0, 0, 0);
      o.quaternion.identity();
      o.scale.set(1, 1, 1);
      o.matrixAutoUpdate = true;
      o.updateMatrix();
      const material = o.material;
      if (/decals|redbull_number/.test(material.name)) {
        material.depthWrite = false;
        material.polygonOffset = true;
        material.polygonOffsetFactor = -1;
        material.polygonOffsetUnits = -2;
        material.alphaTest = 0.04;
        material.roughness = 0.36;
        o.renderOrder = 1;
      }
      if (material.name.startsWith("sidewall")) {
        material.metalness = 0;
        material.roughness = 0.78;
      }
      if (material.name.startsWith("redbull_paint")) {
        material.clearcoat = 0.68;
        material.clearcoatRoughness = 0.29;
        material.roughness = 0.34;
      }
      if (material.map) material.map.anisotropy = 4;
      o.castShadow = !material.transparent;
      o.receiveShadow = !material.transparent;
      group.add(o);
    }
    const bounds = new THREE.Box3().setFromObject(group),
      home = bounds.getCenter(new THREE.Vector3());
    for (const o of meshes) o.position.sub(home);
    group.position.copy(home);
    root.add(group);
    const part = {
      ...info,
      home,
      group,
      size: bounds.getSize(new THREE.Vector3()),
      delta: new THREE.Vector3(...info.delta),
      amount: 0,
      target: 0,
    };
    group.userData.part = part;
    parts.push(part);
  }
  return { root, parts, axes };
}
