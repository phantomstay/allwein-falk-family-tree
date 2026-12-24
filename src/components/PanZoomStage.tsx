import { useEffect, useRef, useState, type ReactNode } from "react";

interface PanZoomStageProps {
  width: number;
  height: number;
  children: ReactNode;
  className?: string;
}

export function PanZoomStage({ width, height, children, className }: PanZoomStageProps) {
  const stageRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [fitScale, setFitScale] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const drag = useRef<{ x: number; y: number; ox: number; oy: number } | null>(null);
  const scaleRef = useRef(scale);
  const fitRef = useRef(fitScale);
  const offsetRef = useRef(offset);
  scaleRef.current = scale;
  fitRef.current = fitScale;
  offsetRef.current = offset;

  const fit = () => {
    const stage = stageRef.current;
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    const next = Math.min((rect.width - 32) / width, (rect.height - 32) / height);
    const fitted = Math.max(0.12, next);
    setFitScale(fitted);
    setScale(fitted);
    setOffset({
      x: (rect.width - width * fitted) / 2,
      y: (rect.height - height * fitted) / 2,
    });
  };

  const zoomAt = (nextScale: number, clientX: number, clientY: number) => {
    const stage = stageRef.current;
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    const currentScale = scaleRef.current;
    const currentOffset = offsetRef.current;
    const clamped = Math.min(fitRef.current * 8, Math.max(fitRef.current * 0.3, nextScale));
    const px = clientX - rect.left;
    const py = clientY - rect.top;
    const worldX = (px - currentOffset.x) / currentScale;
    const worldY = (py - currentOffset.y) / currentScale;
    setScale(clamped);
    setOffset({ x: px - worldX * clamped, y: py - worldY * clamped });
  };

  useEffect(() => {
    fit();
    const onResize = () => fit();
    window.addEventListener("resize", onResize);
    const stage = stageRef.current;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const factor = event.deltaY > 0 ? 0.92 : 1.08;
      zoomAt(scaleRef.current * factor, event.clientX, event.clientY);
    };
    stage?.addEventListener("wheel", onWheel, { passive: false });
    return () => {
      window.removeEventListener("resize", onResize);
      stage?.removeEventListener("wheel", onWheel);
    };
  }, [width, height]);

  return (
    <div
      ref={stageRef}
      className={`pan-stage ${className ?? ""}`}
      onPointerDown={(event) => {
        drag.current = { x: event.clientX, y: event.clientY, ox: offset.x, oy: offset.y };
      }}
      onPointerMove={(event) => {
        if (!drag.current) return;
        const moved = Math.hypot(event.clientX - drag.current.x, event.clientY - drag.current.y);
        if (moved < 4) return;
        if (!(event.currentTarget as HTMLDivElement).hasPointerCapture(event.pointerId)) {
          (event.currentTarget as HTMLDivElement).setPointerCapture(event.pointerId);
        }
        setOffset({
          x: drag.current.ox + (event.clientX - drag.current.x),
          y: drag.current.oy + (event.clientY - drag.current.y),
        });
      }}
      onPointerUp={() => {
        drag.current = null;
      }}
      onPointerCancel={() => {
        drag.current = null;
      }}
    >
      <div className="pan-transform" style={{ width, height, transform: `translate(${offset.x}px, ${offset.y}px) scale(${scale})` }}>
        {children}
      </div>
    </div>
  );
}
