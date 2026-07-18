import "./YieldRangeChart.css";

type Status = "good" | "warning" | "serious" | "critical";

interface Props {
  title: string;
  unit: string;
  min: number;
  p25: number;
  p50: number;
  p75: number;
  max: number;
  markerValue?: number;
  markerLabel?: string;
  status?: Status;
  centerLabel?: string;
  trackLabel?: string;
  bandLabel?: string;
}

const WIDTH = 640;
const HEIGHT = 112;
const TRACK_Y = 40;
const TRACK_H = 20;
const PAD = 16;

function fmt(n: number): string {
  return Math.round(n).toLocaleString();
}

export default function YieldRangeChart({
  title,
  unit,
  min,
  p25,
  p50,
  p75,
  max,
  markerValue,
  markerLabel,
  status,
  centerLabel = "median",
  trackLabel = "full historical range",
  bandLabel = "typical (25th-75th percentile)",
}: Props) {
  const domainMin = Math.min(min, markerValue ?? min);
  const domainMax = Math.max(max, markerValue ?? max);
  const span = domainMax - domainMin || 1;
  const x = (v: number) => PAD + ((v - domainMin) / span) * (WIDTH - PAD * 2);

  const statusColor = status ? `var(--status-${status})` : "var(--accent-550)";

  return (
    <figure className="yrc-root" role="group" aria-label={`${title}: ${fmt(min)} to ${fmt(max)} ${unit}`}>
      <figcaption className="yrc-title">{title}</figcaption>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="yrc-svg" preserveAspectRatio="xMidYMid meet">
        {/* full range track */}
        <rect
          x={x(min)}
          y={TRACK_Y}
          width={x(max) - x(min)}
          height={TRACK_H}
          rx={4}
          className="yrc-track"
        />
        {/* typical range (p25-p75) */}
        <rect
          x={x(p25)}
          y={TRACK_Y}
          width={Math.max(x(p75) - x(p25), 2)}
          height={TRACK_H}
          rx={4}
          className="yrc-band"
        />
        {/* median tick */}
        <line
          x1={x(p50)}
          x2={x(p50)}
          y1={TRACK_Y - 4}
          y2={TRACK_Y + TRACK_H + 4}
          className="yrc-median"
        />
        <text x={x(p50)} y={TRACK_Y - 10} className="yrc-label yrc-label-median" textAnchor="middle">
          {centerLabel} {fmt(p50)}
        </text>

        {/* axis end labels */}
        <text x={x(min)} y={TRACK_Y + TRACK_H + 20} className="yrc-label" textAnchor="start">
          {fmt(min)}
        </text>
        <text x={x(max)} y={TRACK_Y + TRACK_H + 20} className="yrc-label" textAnchor="end">
          {fmt(max)}
        </text>

        {/* farmer marker */}
        {markerValue !== undefined && (
          <g>
            <circle
              cx={x(markerValue)}
              cy={TRACK_Y + TRACK_H / 2}
              r={7}
              fill={statusColor}
              stroke="var(--surface-1)"
              strokeWidth={2}
            >
              <title>{`${markerLabel ?? "Your yield"}: ${fmt(markerValue)} ${unit}`}</title>
            </circle>
            <text
              x={x(markerValue)}
              y={TRACK_Y + TRACK_H + 36}
              className="yrc-label yrc-label-marker"
              textAnchor="middle"
              style={{ fill: statusColor }}
            >
              you: {fmt(markerValue)}
            </text>
          </g>
        )}
      </svg>
      <p className="yrc-key">
        <span className="yrc-key-item">
          <span className="yrc-key-swatch yrc-key-swatch--track" /> {trackLabel}
        </span>
        <span className="yrc-key-item">
          <span className="yrc-key-swatch yrc-key-swatch--band" /> {bandLabel}
        </span>
      </p>
    </figure>
  );
}
