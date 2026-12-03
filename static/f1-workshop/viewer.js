"use strict";
function createViewer(car, ui) {
  const T = THREE,
    stage = document.getElementById("stage"),
    container = document.getElementById("graphics");
  const renderer = new T.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.setClearColor(0, 0);
  renderer.outputColorSpace = T.SRGBColorSpace;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  container.appendChild(renderer.domElement);
  const scene = new T.Scene();
  scene.add(car.root);
  const camera = new T.OrthographicCamera(-5, 5, 3, -3, 0.02, 130);
  const vec = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
  const target = vec(),
    cameraDir = vec(),
    right = vec(),
    up = vec();
  const fill = new T.HemisphereLight(0xf5f8ff, 0x858780, 0.86);
  scene.add(fill);
  const sun = new T.DirectionalLight(0xfff9ee, 1.65);
  sun.position.set(-4, 8, 4);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -8,
    right: 8,
    top: 8,
    bottom: -8,
    near: 0.2,
    far: 27,
  });
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.013;
  scene.add(sun);
  const rim = new T.DirectionalLight(0xe3ebff, 1.2);
  rim.position.set(4, 6, -1);
  scene.add(rim);
  // The same offline HDR illuminates paint, metal and carbon in all camera positions.
  const hdr = new T.RGBELoader().parse(
    decodeLocalAsset(window.STUDIO_HDR).buffer,
  );
  delete window.STUDIO_HDR;
  const environmentMap = new T.DataTexture(
    hdr.data,
    hdr.width,
    hdr.height,
    T.RGBAFormat,
    hdr.type,
  );
  environmentMap.mapping = T.EquirectangularReflectionMapping;
  environmentMap.colorSpace = T.LinearSRGBColorSpace;
  environmentMap.minFilter = T.LinearFilter;
  environmentMap.magFilter = T.LinearFilter;
  environmentMap.flipY = true;
  environmentMap.needsUpdate = true;
  const pmrem = new T.PMREMGenerator(renderer),
    environment = pmrem.fromEquirectangular(environmentMap);
  scene.environment = environment.texture;
  pmrem.dispose();
  environmentMap.dispose();
  const floor = new T.Group();
  scene.add(floor);
  const receiver = new T.Mesh(
    new T.PlaneGeometry(40, 40),
    new T.ShadowMaterial({ color: 0x25292c, opacity: 0.14, depthWrite: false }),
  );
  receiver.rotation.x = -Math.PI / 2;
  receiver.receiveShadow = true;
  floor.add(receiver);
  const gridCanvas = document.createElement("canvas");
  gridCanvas.width = gridCanvas.height = 1024;
  function groundTexture(color) {
    const g = gridCanvas.getContext("2d");
    g.clearRect(0, 0, 1024, 1024);
    g.fillStyle = color;
    for (let x = 0; x <= 1024; x += 16)
      for (let y = 0; y <= 1024; y += 16) {
        const dist = Math.hypot((x - 512) / 550, (y - 512) / 550);
        g.globalAlpha = Math.max(0, 1 - dist) * 0.25;
        g.fillRect(x, y, 1.25, 1.25);
      }
    g.globalAlpha = 1;
    const t = new T.CanvasTexture(gridCanvas);
    t.anisotropy = 4;
    return t;
  }
  const groundMat = new T.MeshBasicMaterial({
    map: groundTexture("#616967"),
    transparent: true,
    depthWrite: false,
  });
  const grid = new T.Mesh(new T.PlaneGeometry(18, 18), groundMat);
  grid.rotation.x = -Math.PI / 2;
  grid.position.y = -0.002;
  floor.add(grid);
  const shadowTex = document.createElement("canvas");
  shadowTex.width = shadowTex.height = 128;
  const sh = shadowTex.getContext("2d");
  const grad = sh.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, "rgba(18,22,26,.65)");
  grad.addColorStop(0.44, "rgba(20,23,25,.42)");
  grad.addColorStop(1, "rgba(20,23,25,0)");
  sh.fillStyle = grad;
  sh.fillRect(0, 0, 128, 128);
  const shadowMat = new T.MeshBasicMaterial({
    map: new T.CanvasTexture(shadowTex),
    transparent: true,
    depthWrite: false,
    opacity: 0.7,
  });
  function smudge(x, z, length, width, material) {
    const g = new T.Mesh(new T.PlaneGeometry(length, width), material);
    g.rotation.x = -Math.PI / 2;
    g.position.set(x, 0.004, z);
    floor.add(g);
    return g;
  }
  smudge(-0.1, 0, 5.2, 1.85, shadowMat);
  const contactMat = shadowMat.clone();
  for (const p of car.parts.filter((p) => p.english === "Slick tyre"))
    smudge(p.home.x, p.home.z, 0.7, 0.48, contactMat);
  const blueprint = new T.MeshStandardMaterial({
    color: 0x5496a8,
    metalness: 0.3,
    roughness: 0.55,
    side: T.DoubleSide,
  });
  const blueprintRubber = new T.MeshStandardMaterial({
    color: 0x263e4c,
    metalness: 0.14,
    roughness: 0.75,
    side: T.DoubleSide,
  });
  const edgeMaterial = new T.LineBasicMaterial({
    color: 0x9de4ef,
    transparent: true,
    opacity: 0.59,
  });
  const selectable = [];
  car.parts.forEach((p) =>
    p.group.children.forEach((o) => {
      if (!o.isMesh) return;
      o.userData.original = o.material;
      selectable.push(o);
    }),
  );
  const guideGeometry = new T.BufferGeometry(),
    guideEnds = new T.Float32BufferAttribute(6, 3);
  const guideDistances = new T.Float32BufferAttribute([0, 0], 1);
  guideGeometry.setAttribute("position", guideEnds);
  guideGeometry.setAttribute("lineDistance", guideDistances);
  const guideLine = new T.Line(
    guideGeometry,
    new T.LineDashedMaterial({
      color: 0xc34a34,
      dashSize: 0.055,
      gapSize: 0.038,
      transparent: true,
      opacity: 0.78,
      depthTest: false,
    }),
  );
  guideLine.frustumCulled = false;
  guideLine.renderOrder = 7;
  guideLine.visible = false;
  scene.add(guideLine);
  let selected = car.parts[0],
    isolated = false,
    theme = "bench",
    explicitSelection = false,
    highlight = null;
  let azimuth = -0.56,
    elevation = 0.31,
    zoom = 1,
    width = 1,
    height = 1,
    frame = 0,
    previous = 0;
  let poseDirty = true,
    shadowDirty = true,
    geometryDirty = true,
    extents = [];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const label = document.getElementById("part-label"),
    ray = new T.Raycaster(),
    pointer = new T.Vector2();
  function drawSoon() {
    if (!frame) frame = requestAnimationFrame(draw);
  }
  function geometryChanged() {
    geometryDirty = true;
    poseDirty = true;
    shadowDirty = true;
    drawSoon();
  }
  function setSelected(p, show = true) {
    if (highlight) {
      highlight.parent.remove(highlight);
      highlight.geometry.dispose();
      highlight.material.dispose();
      highlight = null;
    }
    selected = p;
    explicitSelection = show;
    label.textContent = p.name;
    if (isolated) car.parts.forEach((q) => (q.group.visible = q === p));
    if (show && !isolated) {
      const casing = new T.BoxGeometry(
        Math.max(0.075, p.size.x + 0.025),
        Math.max(0.075, p.size.y + 0.025),
        Math.max(0.075, p.size.z + 0.025),
      );
      // Short corner marks identify thin or hidden selections without masking adjacent hardware.
      const pos = [],
        b = [
          casing.parameters.width / 2,
          casing.parameters.height / 2,
          casing.parameters.depth / 2,
        ];
      for (const x of [-1, 1])
        for (const y of [-1, 1])
          for (const z of [-1, 1]) {
            const start = [x * b[0], y * b[1], z * b[2]];
            for (let axis = 0; axis < 3; axis++) {
              const end = start.slice();
              end[axis] -=
                Math.sign(end[axis]) * Math.min(0.09, b[axis] * 0.55);
              pos.push(...start, ...end);
            }
          }
      casing.dispose();
      const geometry = new T.BufferGeometry();
      geometry.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
      highlight = new T.LineSegments(
        geometry,
        new T.LineBasicMaterial({
          color: theme === "drawing" ? 0xffce74 : 0xf14c31,
          depthTest: false,
        }),
      );
      highlight.renderOrder = 8;
      p.group.add(highlight);
    }
    geometryChanged();
  }
  function solo(on) {
    isolated = on;
    car.parts.forEach((p) => (p.group.visible = !on || p === selected));
    floor.visible = !on;
    zoom = 1;
    setSelected(selected, true);
  }
  function setTheme(t) {
    theme = t;
    selectable.forEach((o) => {
      const original = o.userData.original;
      if (t === "drawing" && !original.transparent) {
        o.material = original.roughness > 0.68 ? blueprintRubber : blueprint;
        if (!o.userData.edges) {
          const edges = new T.LineSegments(
            new T.EdgesGeometry(o.geometry, 34),
            edgeMaterial,
          );
          o.userData.edges = edges;
          o.add(edges);
        }
        o.userData.edges.visible = true;
      } else {
        o.material = original;
        if (o.userData.edges) o.userData.edges.visible = false;
      }
    });
    groundMat.map.dispose();
    groundMat.map = groundTexture(t === "bench" ? "#64716d" : "#d1e5e6");
    fill.intensity = t === "exhibit" ? 0.72 : 0.86;
    rim.intensity = t === "exhibit" ? 1.7 : 1.2;
    renderer.toneMappingExposure = t === "exhibit" ? 1.02 : 1.04;
    if (explicitSelection) setSelected(selected);
    geometryChanged();
  }
  const views = {
    iso: [-0.56, 0.31],
    side: [0, 0.012],
    top: [0, Math.PI / 2 - 0.001],
    front: [-Math.PI / 2, 0.012],
  };
  function preset(key) {
    if (!views[key]) return;
    [azimuth, elevation] = views[key];
    zoom = 1;
    poseDirty = true;
    drawSoon();
  }
  function setZoom(factor) {
    zoom = T.MathUtils.clamp(zoom * factor, 0.55, 4.5);
    poseDirty = true;
    drawSoon();
  }
  function fit() {
    zoom = 1;
    poseDirty = true;
    drawSoon();
  }
  function orbit(dx, dy) {
    azimuth -= dx * 0.008;
    elevation = T.MathUtils.clamp(elevation + dy * 0.007, -1.47, 1.565);
    poseDirty = true;
    ui.freeCamera();
    drawSoon();
  }
  function updateBox() {
    extents = [];
    let minY = Infinity,
      amount = 0;
    for (const p of car.parts)
      if (p.group.visible) {
        const c = p.group.position,
          r = p.size;
        for (const x of [-0.5, 0.5])
          for (const y of [-0.5, 0.5])
            for (const z of [-0.5, 0.5])
              extents.push(vec(c.x + x * r.x, c.y + y * r.y, c.z + z * r.z));
        minY = Math.min(minY, c.y - r.y / 2);
        amount = Math.max(amount, p.amount);
      }
    floor.position.y = Math.min(0, minY - 0.009);
    shadowMat.opacity = 0.72 * (1 - amount);
    contactMat.opacity = 0.93 * (1 - amount);
    geometryDirty = false;
  }
  function updatePose() {
    cameraDir.set(
      Math.sin(azimuth) * Math.cos(elevation),
      Math.sin(elevation),
      Math.cos(azimuth) * Math.cos(elevation),
    );
    right.crossVectors(vec(0, 1, 0), cameraDir).normalize();
    up.crossVectors(cameraDir, right).normalize();
    const bounds = new T.Box3().setFromPoints(extents);
    bounds.getCenter(target);
    let xmin = Infinity,
      xmax = -Infinity,
      ymin = Infinity,
      ymax = -Infinity;
    for (const v of extents) {
      const delta = v.clone().sub(target),
        a = delta.dot(right),
        b = delta.dot(up);
      xmin = Math.min(xmin, a);
      xmax = Math.max(xmax, a);
      ymin = Math.min(ymin, b);
      ymax = Math.max(ymax, b);
    }
    target
      .addScaledVector(right, (xmin + xmax) / 2)
      .addScaledVector(up, (ymin + ymax) / 2);
    const aspect = width / height,
      marginX = width < 500 ? 1.09 : 1.1,
      marginY = height < 350 ? 1.62 : 1.42;
    const half =
      Math.max(
        ((xmax - xmin) * marginX) / (2 * aspect),
        ((ymax - ymin) * marginY) / 2,
        isolated ? 0.12 : 1.0,
      ) / zoom;
    camera.left = -half * aspect;
    camera.right = half * aspect;
    camera.top = half;
    camera.bottom = -half;
    camera.position.copy(target).addScaledVector(cameraDir, 24);
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    const axis = document.getElementById("axis");
    axis.replaceChildren();
    const svgNS = "http://www.w3.org/2000/svg";
    for (const [name, axisDir, color] of [
      ["X", vec(1, 0, 0), theme === "bench" ? "#9d463e" : "#ff9b91"],
      ["Y", vec(0, 1, 0), theme === "bench" ? "#486c55" : "#aadaaa"],
      ["Z", vec(0, 0, 1), theme === "bench" ? "#4c6884" : "#aedcff"],
    ]) {
      const x = 30 + 18 * right.dot(axisDir),
        y = 30 - 18 * up.dot(axisDir);
      const line = document.createElementNS(svgNS, "line");
      for (const [k, v] of Object.entries({
        x1: 30,
        y1: 30,
        x2: x,
        y2: y,
        stroke: color,
        "stroke-width": 1.4,
      }))
        line.setAttribute(k, v);
      axis.append(line);
      const text = document.createElementNS(svgNS, "text");
      text.setAttribute("x", x + (x >= 30 ? 2 : -5));
      text.setAttribute("y", y + (y >= 30 ? 7 : -3));
      text.setAttribute("fill", color);
      text.textContent = name;
      axis.append(text);
    }
    poseDirty = false;
  }
  function draw(now) {
    frame = 0;
    const dt = Math.min(50, Math.max(1, now - (previous || now - 16)));
    previous = now;
    let animation = false,
      changed = false;
    for (const p of car.parts) {
      if (p.amount === p.target) continue;
      p.amount = reduce.matches
        ? p.target
        : T.MathUtils.lerp(p.amount, p.target, 1 - Math.exp(-dt / 87));
      if (Math.abs(p.target - p.amount) < 0.003) p.amount = p.target;
      else animation = true;
      p.group.position.copy(p.home).addScaledVector(p.delta, p.amount);
      changed = true;
    }
    if (changed) {
      geometryDirty = true;
      shadowDirty = true;
      poseDirty = true;
    }
    if (geometryDirty) updateBox();
    if (poseDirty) updatePose();
    if (shadowDirty) {
      renderer.shadowMap.needsUpdate = true;
      shadowDirty = false;
    }
    guideLine.visible =
      explicitSelection && !isolated && selected.amount > 0.01;
    if (guideLine.visible) {
      const a = selected.home,
        b = selected.group.position;
      guideEnds.setXYZ(0, a.x, a.y, a.z);
      guideEnds.setXYZ(1, b.x, b.y, b.z);
      guideEnds.needsUpdate = true;
      guideDistances.setX(1, a.distanceTo(b));
      guideDistances.needsUpdate = true;
    }
    if (explicitSelection && !isolated) {
      const pp = selected.group.position.clone();
      pp.y += selected.size.y * 0.48;
      pp.project(camera);
      label.hidden = pp.x < -1 || pp.x > 1 || pp.y < -0.88 || pp.y > 0.82;
      if (!label.hidden) {
        label.style.left =
          Math.max(
            3,
            Math.min(width - label.offsetWidth - 12, ((pp.x + 1) * width) / 2),
          ) + "px";
        label.style.top = ((1 - pp.y) * height) / 2 + "px";
      }
    } else label.hidden = true;
    renderer.render(scene, camera);
    if (animation) drawSoon();
  }
  function resize() {
    width = Math.max(1, container.clientWidth);
    height = Math.max(1, container.clientHeight);
    renderer.setSize(width, height, false);
    poseDirty = true;
    drawSoon();
  }
  new ResizeObserver(resize).observe(container);
  resize();
  function hit(x, y) {
    const rect = container.getBoundingClientRect();
    pointer.set(
      (2 * (x - rect.left)) / rect.width - 1,
      1 - (2 * (y - rect.top)) / rect.height,
    );
    ray.setFromCamera(pointer, camera);
    return ray.intersectObjects(
      selectable.filter((o) => o.parent.visible),
      false,
    )[0]?.object.parent.userData.part;
  }
  const fingers = new Map();
  let moved = false,
    start = [0, 0],
    pinch = 0;
  const distance = () => {
    const [a, b] = [...fingers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  container.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    stage.focus({ preventScroll: true });
    container.setPointerCapture(e.pointerId);
    container.classList.add("grabbing");
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (fingers.size === 1) {
      start = [e.clientX, e.clientY];
      moved = false;
    } else if (fingers.size === 2) {
      moved = true;
      pinch = distance();
    }
  });
  container.addEventListener("pointermove", (e) => {
    const old = fingers.get(e.pointerId);
    if (!old) return;
    fingers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (fingers.size === 2) {
      const d = distance();
      if (d > 0 && pinch > 0) setZoom(d / pinch);
      pinch = d;
    } else if (fingers.size === 1) {
      if (Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 4)
        moved = true;
      if (moved) orbit(e.clientX - old.x, e.clientY - old.y);
    }
  });
  function release(e) {
    if (!fingers.has(e.pointerId)) return;
    if (e.type === "pointerup" && !moved && fingers.size === 1) {
      const p = hit(e.clientX, e.clientY);
      if (p) ui.select(p);
    }
    fingers.delete(e.pointerId);
    if (!fingers.size) container.classList.remove("grabbing");
  }
  for (const key of ["pointerup", "pointercancel", "lostpointercapture"])
    container.addEventListener(key, release);
  container.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      setZoom(Math.exp(-T.MathUtils.clamp(e.deltaY, -180, 180) * 0.0017));
    },
    { passive: false },
  );
  stage.addEventListener("keydown", (e) => {
    if (e.target !== stage) return;
    const dirs = {
      ArrowLeft: [12, 0],
      ArrowRight: [-12, 0],
      ArrowUp: [0, 10],
      ArrowDown: [0, -10],
    };
    if (dirs[e.key]) orbit(...dirs[e.key]);
    else if (["+", "="].includes(e.key)) setZoom(1.16);
    else if (e.key === "-") setZoom(1 / 1.16);
    else if (e.key === "0") fit();
    else return;
    e.preventDefault();
  });
  setSelected(selected, false);
  return { setSelected, solo, setTheme, preset, setZoom, fit, drawSoon };
}
