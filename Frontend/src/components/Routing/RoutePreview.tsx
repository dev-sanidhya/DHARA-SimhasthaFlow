import React, { useMemo } from 'react';
import type { RouteResponse } from '@/lib/api';

interface Props {
  route: RouteResponse;
  width?: number;
  height?: number;
}

// Simple SVG preview of waypoints (no map deps). Projects lon/lat to a viewBox.
export const RoutePreview: React.FC<Props> = ({ route, width = 600, height = 260 }) => {
  const { polyline, points, bounds } = useMemo(() => {
    const wps = route.waypoints || [];
    if (wps.length === 0) {
      return { polyline: '', points: [], bounds: null as any };
    }
    let minX = Number.POSITIVE_INFINITY, maxX = Number.NEGATIVE_INFINITY;
    let minY = Number.POSITIVE_INFINITY, maxY = Number.NEGATIVE_INFINITY;
    for (const [x, y] of wps) {
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    // include facilities in bounds
    (route.facilities || []).forEach(f => {
      const [fx, fy] = f.location;
      if (fx < minX) minX = fx; if (fx > maxX) maxX = fx;
      if (fy < minY) minY = fy; if (fy > maxY) maxY = fy;
    });

    // padding
    const padX = (maxX - minX) * 0.1 || 0.001;
    const padY = (maxY - minY) * 0.1 || 0.001;
    minX -= padX; maxX += padX; minY -= padY; maxY += padY;

    const project = (x: number, y: number) => {
      const px = ((x - minX) / (maxX - minX)) * width;
      const py = height - ((y - minY) / (maxY - minY)) * height; // invert Y
      return [px, py] as const;
    };

    const pts = wps.map(([x, y]) => project(x, y));
    const line = pts.map(([px, py]) => `${px.toFixed(1)},${py.toFixed(1)}`).join(' ');
    return { polyline: line, points: pts, bounds: { minX, maxX, minY, maxY } };
  }, [route, width, height]);

  return (
    <div className="w-full overflow-hidden rounded-md border">
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
        <rect x={0} y={0} width={width} height={height} fill="var(--muted)" opacity={0.25} />
        {/* route line */}
        {polyline && (
          <polyline points={polyline} fill="none" stroke="var(--primary)" strokeWidth={3} strokeLinejoin="round" strokeLinecap="round" />
        )}
        {/* start/end */}
        {points.length > 0 && (
          <>
            <circle cx={points[0][0]} cy={points[0][1]} r={5} fill="var(--success)" />
            <circle cx={points[points.length - 1][0]} cy={points[points.length - 1][1]} r={5} fill="var(--destructive)" />
          </>
        )}
        {/* facilities */}
        {(route.facilities || []).map((f, i) => {
          // basic projection matching the earlier bounds
          // recompute small projector here to avoid sharing from useMemo closure
          const wps = route.waypoints || [];
          let minX = Number.POSITIVE_INFINITY, maxX = Number.NEGATIVE_INFINITY;
          let minY = Number.POSITIVE_INFINITY, maxY = Number.NEGATIVE_INFINITY;
          for (const [x, y] of wps) {
            if (x < minX) minX = x; if (x > maxX) maxX = x;
            if (y < minY) minY = y; if (y > maxY) maxY = y;
          }
          (route.facilities || []).forEach(ff => {
            const [fx, fy] = ff.location;
            if (fx < minX) minX = fx; if (fx > maxX) maxX = fx;
            if (fy < minY) minY = fy; if (fy > maxY) maxY = fy;
          });
          const padX = (maxX - minX) * 0.1 || 0.001;
          const padY = (maxY - minY) * 0.1 || 0.001;
          minX -= padX; maxX += padX; minY -= padY; maxY += padY;
          const project = (x: number, y: number) => {
            const px = ((x - minX) / (maxX - minX)) * width;
            const py = height - ((y - minY) / (maxY - minY)) * height;
            return [px, py] as const;
          };
          const [cx, cy] = project(f.location[0], f.location[1]);
          const color = f.type === 'water' ? 'var(--accent)' : 'var(--warning)';
          return <circle key={i} cx={cx} cy={cy} r={3.5} fill={color} />;
        })}
      </svg>
    </div>
  );
};

export default RoutePreview;
