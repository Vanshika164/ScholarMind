import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import type { ResearchQueryDetail } from "../types/research";

interface GraphNodeMeta {
  id: string;
  label: string;
  kind: "topic" | "task" | "verified" | "conflicting" | "unsupported" | "source";
  detail: string;
}

export function ThreeKnowledgeGraph({ detail }: { detail: ResearchQueryDetail }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNodeMeta | null>(null);
  const [webglUnsupported, setWebglUnsupported] = useState(false);

  const nodeGraph = useMemo(() => {
    const items: { meta: GraphNodeMeta; pos: THREE.Vector3; color: number; size: number; parentIdx?: number }[] = [];

    items.push({
      meta: {
        id: "root",
        label: detail.query_text.slice(0, 70),
        kind: "topic",
        detail: `Stage: ${detail.current_stage} | Depth: ${detail.depth}`,
      },
      pos: new THREE.Vector3(0, 0, 0),
      color: 0x0f766e,
      size: 0.34,
    });

    detail.tasks.forEach((t, idx) => {
      const angle = (idx / Math.max(1, detail.tasks.length)) * Math.PI * 2;
      items.push({
        meta: {
          id: t.id,
          label: t.title,
          kind: "task",
          detail: `Search query: "${t.search_query}" (${t.status})`,
        },
        pos: new THREE.Vector3(Math.cos(angle) * 1.9, Math.sin(idx * 1.3) * 0.65, Math.sin(angle) * 1.9),
        color: 0x1d4ed8,
        size: 0.19,
        parentIdx: 0,
      });
    });

    detail.findings.forEach((f, idx) => {
      const angle = (idx / Math.max(1, detail.findings.length)) * Math.PI * 2 + 0.4;
      const status = f.verification_status;
      const kind = status === "verified" ? "verified" : status === "conflicting" ? "conflicting" : "unsupported";
      const color = kind === "verified" ? 0x059669 : kind === "conflicting" ? 0xd97706 : 0xdc2626;
      items.push({
        meta: {
          id: f.id,
          label: f.claim.slice(0, 85),
          kind,
          detail: `${status.toUpperCase()} (${Math.round(f.confidence_score * 100)}% conf.) — ${f.summary.slice(0, 140)}`,
        },
        pos: new THREE.Vector3(Math.cos(angle) * 3.1, ((idx % 3) - 1) * 1.15, Math.sin(angle) * 3.1),
        color,
        size: 0.16,
        parentIdx: 0,
      });
    });

    detail.sources.slice(0, 16).forEach((s, idx) => {
      const phi = Math.acos(1 - (2 * (idx + 0.5)) / Math.max(1, Math.min(16, detail.sources.length)));
      const theta = Math.PI * (1 + Math.sqrt(5)) * idx;
      const r = 4.2;
      items.push({
        meta: {
          id: s.id,
          label: s.title.slice(0, 75),
          kind: "source",
          detail: `${s.provider.toUpperCase()} • ${s.published_date || "n.d."} • Credibility ${Math.round(s.credibility_score * 100)}%`,
        },
        pos: new THREE.Vector3(
          r * Math.sin(phi) * Math.cos(theta),
          r * Math.cos(phi) * 0.7,
          r * Math.sin(phi) * Math.sin(theta)
        ),
        color: 0x475569,
        size: 0.12,
        parentIdx: 0,
      });
    });

    return items;
  }, [detail]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setWebglUnsupported(true);
      return;
    }

    const width = container.clientWidth || 600;
    const height = container.clientHeight || 340;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 100);
    camera.position.set(0, 1.4, 9.2);
    camera.lookAt(0, 0, 0);

    const group = new THREE.Group();
    scene.add(group);

    const meshes: THREE.Mesh[] = [];
    const linePositions: number[] = [];

    nodeGraph.forEach((node) => {
      const geo = new THREE.SphereGeometry(node.size, 18, 18);
      const mat = new THREE.MeshBasicMaterial({ color: node.color });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.copy(node.pos);
      mesh.userData = node.meta;
      group.add(mesh);
      meshes.push(mesh);

      if (node.parentIdx !== undefined && nodeGraph[node.parentIdx]) {
        const parent = nodeGraph[node.parentIdx].pos;
        linePositions.push(parent.x, parent.y, parent.z, node.pos.x, node.pos.y, node.pos.z);
      }
    });

    if (linePositions.length > 0) {
      const lGeo = new THREE.BufferGeometry();
      lGeo.setAttribute("position", new THREE.Float32BufferAttribute(linePositions, 3));
      const lMat = new THREE.LineBasicMaterial({ color: 0xcbd5e1, transparent: true, opacity: 0.7 });
      group.add(new THREE.LineSegments(lGeo, lMat));
    }

    let isDragging = false;
    let prevX = 0;
    let prevY = 0;
    let rotY = 0;
    let rotX = 0.15;

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    const onDown = (e: PointerEvent) => {
      isDragging = true;
      prevX = e.clientX;
      prevY = e.clientY;
    };
    const onUp = () => {
      isDragging = false;
    };
    const onMove = (e: PointerEvent) => {
      const rect = container.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      if (isDragging) {
        rotY += (e.clientX - prevX) * 0.008;
        rotX += (e.clientY - prevY) * 0.008;
        prevX = e.clientX;
        prevY = e.clientY;
      } else {
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(meshes);
        if (hits.length > 0) {
          setSelectedNode(hits[0].object.userData as GraphNodeMeta);
        }
      }
    };

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", onDown);
    window.addEventListener("pointerup", onUp);
    dom.addEventListener("pointermove", onMove);

    const onResize = () => {
      if (!container) return;
      const w = container.clientWidth || 600;
      const h = container.clientHeight || 340;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", onResize);

    let rafId = 0;
    const animate = () => {
      rafId = requestAnimationFrame(animate);
      if (!isDragging) {
        rotY += 0.0025;
      }
      group.rotation.y = rotY;
      group.rotation.x = rotX;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("pointerup", onUp);
      dom.removeEventListener("pointerdown", onDown);
      dom.removeEventListener("pointermove", onMove);
      renderer.dispose();
      if (dom.parentNode === container) {
        container.removeChild(dom);
      }
    };
  }, [nodeGraph]);

  return (
    <div className="paper-card rounded-2xl p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-stone-900">Topic & Evidence Map (3D)</h3>
          <p className="text-xs text-stone-500">
            Drag to rotate • Hover any node to inspect subtasks, claims, or sources
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-stone-600">
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-teal-700" /> Topic</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-blue-700" /> Subtask</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-emerald-600" /> Verified</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-amber-600" /> Conflicting</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-red-600" /> Unsupported</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-slate-600" /> Source</span>
        </div>
      </div>

      {webglUnsupported ? (
        <div className="flex h-72 items-center justify-center rounded-xl bg-stone-100 text-xs text-stone-500">
          3D Knowledge Map unavailable in this browser.
        </div>
      ) : (
        <div
          ref={containerRef}
          className="h-72 w-full cursor-grab rounded-xl border border-stone-200 bg-[#FAF9F5] active:cursor-grabbing"
        />
      )}

      {selectedNode && (
        <div className="mt-3 rounded-xl border border-stone-200 bg-stone-50 p-3 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-stone-900">{selectedNode.label}</span>
            <span className="rounded bg-stone-200/80 px-2 py-0.5 text-[10px] font-medium uppercase text-stone-700">
              {selectedNode.kind}
            </span>
          </div>
          <p className="mt-1 text-stone-600">{selectedNode.detail}</p>
        </div>
      )}
    </div>
  );
}
