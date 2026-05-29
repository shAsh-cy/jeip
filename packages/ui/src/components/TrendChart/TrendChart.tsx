import React, { useState, useRef } from "react";
import { textColors, borderColors, brandColors } from "../../tokens/colors";
import { spacing } from "../../tokens/spacing";
import { fontFamily, fontSize, fontWeight } from "../../tokens/typography";
import { injectStyles } from "../../utils/injectStyles";

export interface WeeklyTrendPoint {
  week_start: string;
  average_score: number;
  ticket_count: number;
}

export interface TrendChartProps {
  /** Time-series quality score history points */
  points: WeeklyTrendPoint[];
  /** Fixed height of the chart canvas (defaults to 160) */
  height?: number;
  /** Optional class name */
  className?: string;
  /** Optional style override */
  style?: React.CSSProperties;
}

/**
 * TrendChart is a polished, dependency-free SVG time-series visualizer.
 * Renders high-quality grid lines, custom path strokes, and interactive dot hover states
 * with a floating, absolute-positioned HTML tooltip showing weekly ticket details.
 */
export const TrendChart: React.FC<TrendChartProps> = ({
  points,
  height = 160,
  className = "",
  style,
}) => {
  injectStyles();
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [tooltipPos, setTooltipPos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);

  if (!points || points.length === 0) {
    return (
      <div
        className={className}
        style={{
          fontFamily: fontFamily.sans,
          height: `${height}px`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          border: `1px solid ${borderColors.default}`,
          borderRadius: "4px",
          backgroundColor: "#F4F5F7",
          color: textColors.subtle,
          fontSize: fontSize.sm,
          ...style,
        }}
      >
        No trend data available.
      </div>
    );
  }

  // Constants for chart layout margins
  const padding = { top: 15, right: 15, bottom: 25, left: 30 };
  const chartWidth = 320; // Standard nominal width of SVG inside a sidebar
  const chartHeight = height;

  const innerWidth = chartWidth - padding.left - padding.right;
  const innerHeight = chartHeight - padding.top - padding.bottom;

  // Calculate coordinates for all data points
  // Y-axis is always locked between 0 and 100 to represent the composite score
  const coordinates = points.map((p, i) => {
    const x = padding.left + (points.length > 1 ? (i / (points.length - 1)) * innerWidth : innerWidth / 2);
    const y = padding.top + innerHeight - (p.average_score / 100) * innerHeight;
    return { x, y };
  });

  // Assemble the SVG path string
  let pathD = "";
  if (coordinates.length > 0) {
    pathD = `M ${coordinates[0].x} ${coordinates[0].y}`;
    for (let i = 1; i < coordinates.length; i++) {
      pathD += ` L ${coordinates[i].x} ${coordinates[i].y}`;
    }
  }

  // Assemble the area path string (filled area below the line)
  let areaD = "";
  if (coordinates.length > 0) {
    areaD = `${pathD} L ${coordinates[coordinates.length - 1].x} ${padding.top + innerHeight} L ${coordinates[0].x} ${padding.top + innerHeight} Z`;
  }

  const handleMouseMove = (e: React.MouseEvent, index: number, cx: number, cy: number) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    
    // Position the tooltip relative to the container element
    const xPos = cx;
    const yPos = cy;

    setHoveredIdx(index);
    setTooltipPos({ x: xPos, y: yPos });
  };

  const handleMouseLeave = () => {
    setHoveredIdx(null);
  };

  // Format date for labels: YYYY-MM-DD -> e.g. "May 24" or "05-24"
  const formatDateLabel = (dateStr: string) => {
    try {
      const date = new Date(dateStr);
      if (isNaN(date.getTime())) return dateStr;
      return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
    } catch {
      return dateStr;
    }
  };

  return (
    <div
      ref={containerRef}
      className={className}
      style={{
        position: "relative",
        fontFamily: fontFamily.sans,
        display: "inline-block",
        width: "100%",
        ...style,
      }}
    >
      <svg
        viewBox={`0 0 ${chartWidth} ${chartHeight}`}
        width="100%"
        height={height}
        style={{ overflow: "visible" }}
      >
        {/* Horizontal Grid Lines */}
        {[0, 25, 50, 75, 100].map((scoreLevel) => {
          const y = padding.top + innerHeight - (scoreLevel / 100) * innerHeight;
          return (
            <g key={scoreLevel}>
              {/* Grid line */}
              <line
                x1={padding.left}
                y1={y}
                x2={chartWidth - padding.right}
                y2={y}
                stroke="#DFE1E6"
                strokeWidth={1}
                strokeDasharray="2, 4"
              />
              {/* Y Axis Label */}
              <text
                x={padding.left - 6}
                y={y + 3}
                fill={textColors.subtle}
                fontSize="9px"
                fontWeight={fontWeight.medium}
                textAnchor="end"
              >
                {scoreLevel}
              </text>
            </g>
          );
        })}

        {/* Shaded Area Below the Line */}
        {areaD && (
          <path
            d={areaD}
            fill="rgba(0, 82, 204, 0.08)"
            stroke="none"
          />
        )}

        {/* The Main Trend Line */}
        {pathD && (
          <path
            d={pathD}
            fill="none"
            stroke={brandColors.primary}
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}

        {/* Point Circles & Hover Targets */}
        {coordinates.map((coord, i) => {
          const isPointHovered = hoveredIdx === i;
          
          return (
            <g key={i}>
              {/* Core visual point */}
              <circle
                cx={coord.x}
                cy={coord.y}
                r={isPointHovered ? 5 : 3.5}
                fill={isPointHovered ? "#FFFFFF" : brandColors.primary}
                stroke={brandColors.primary}
                strokeWidth={isPointHovered ? 2 : 1}
                style={{ transition: "r 0.15s ease, fill 0.15s ease" }}
              />

              {/* Large transparent hit target for easier mouse interactions */}
              <circle
                cx={coord.x}
                cy={coord.y}
                r={12}
                fill="transparent"
                style={{ cursor: "pointer" }}
                onMouseMove={(e) => handleMouseMove(e, i, coord.x, coord.y)}
                onMouseLeave={handleMouseLeave}
              />
            </g>
          );
        })}

        {/* X-axis date labels for first and last point (keeps dense sidebar clean) */}
        {points.length > 0 && (
          <>
            {/* First date */}
            <text
              x={coordinates[0].x}
              y={chartHeight - 6}
              fill={textColors.subtle}
              fontSize="9px"
              fontWeight={fontWeight.medium}
              textAnchor="start"
            >
              {formatDateLabel(points[0].week_start)}
            </text>
            
            {/* Last date */}
            {points.length > 1 && (
              <text
                x={coordinates[coordinates.length - 1].x}
                y={chartHeight - 6}
                fill={textColors.subtle}
                fontSize="9px"
                fontWeight={fontWeight.medium}
                textAnchor="end"
              >
                {formatDateLabel(points[points.length - 1].week_start)}
              </text>
            )}
          </>
        )}
      </svg>

      {/* Floating Tooltip HTML element */}
      {hoveredIdx !== null && points[hoveredIdx] && (
        <div
          className="jeip-chart-tooltip"
          style={{
            left: `${(tooltipPos.x / chartWidth) * 100}%`,
            top: `${tooltipPos.y}px`,
            opacity: 1,
          }}
        >
          <div style={{ fontWeight: fontWeight.bold, fontSize: "10px", marginBottom: "2px" }}>
            Week of {formatDateLabel(points[hoveredIdx].week_start)}
          </div>
          <div>Avg Score: <strong style={{ color: "#36B37E" }}>{Math.round(points[hoveredIdx].average_score)}</strong></div>
          <div>Tickets: {points[hoveredIdx].ticket_count}</div>
        </div>
      )}
    </div>
  );
};
