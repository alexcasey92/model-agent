import { useState } from "react";

function formatChartValue(value, format) {
  if (value == null) {
    return "—";
  }

  if (format === "currency") {
    return value < 0 ? `($${Math.abs(value)}m)` : `$${value}m`;
  }

  if (format === "percent") {
    return `${value}%`;
  }

  if (format === "multiple") {
    return `${value.toFixed(1)}x`;
  }

  return `${value}`;
}

function buildLinePath(points) {
  return points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
}

function clampChartMax(value) {
  if (!Number.isFinite(value) || value <= 0) {
    return 1;
  }

  return value;
}

export function InteractiveLineChart({ labels, series, format = "currency", defaultIndex = labels.length - 1 }) {
  const [activeIndex, setActiveIndex] = useState(defaultIndex);
  const width = 620;
  const height = 250;
  const padding = { top: 20, right: 16, bottom: 40, left: 16 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const step = labels.length > 1 ? plotWidth / (labels.length - 1) : plotWidth;
  const maxValue = clampChartMax(
    Math.max(...series.flatMap((item) => item.values.filter((value) => value != null))) * 1.18,
  );
  const xFor = (index) => padding.left + step * index;
  const yFor = (value) => padding.top + plotHeight - (value / maxValue) * plotHeight;
  const gridValues = Array.from({ length: 4 }, (_, index) => (maxValue / 3) * index);
  const tooltipLeft = (xFor(activeIndex) / width) * 100;
  const tooltipTop = (Math.min(...series.map((item) => yFor(item.values[activeIndex]))) / height) * 100;

  return (
    <div className="iwf-chart-shell">
      <div className="iwf-chart-summary">
        <div className="iwf-chart-stage">{labels[activeIndex]}</div>
        <div className="iwf-chart-legend">
          {series.map((item) => (
            <div key={item.key} className="iwf-chart-legend-item">
              <span className="iwf-chart-swatch" style={{ background: item.color }} />
              <span>{item.label}</span>
              <strong className="iwf-chart-legend-value">{formatChartValue(item.values[activeIndex], format)}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="iwf-chart-plot">
        <div className="iwf-chart-tooltip" style={{ left: `${tooltipLeft}%`, top: `${tooltipTop}%` }}>
          <div className="iwf-chart-tooltip-title">{labels[activeIndex]}</div>
          {series.map((item) => (
            <div key={`${item.key}-${labels[activeIndex]}`} className="iwf-chart-tooltip-row">
              <span className="iwf-chart-swatch" style={{ background: item.color }} />
              <span>{item.label}</span>
              <strong>{formatChartValue(item.values[activeIndex], format)}</strong>
            </div>
          ))}
        </div>

        <svg viewBox={`0 0 ${width} ${height}`} className="iwf-chart-svg" role="img" aria-label="Synthetic trend chart">
          {gridValues.map((value) => (
            <line
              key={value}
              x1={padding.left}
              x2={width - padding.right}
              y1={yFor(value)}
              y2={yFor(value)}
              className="iwf-chart-grid-line"
            />
          ))}

          <line
            x1={xFor(activeIndex)}
            x2={xFor(activeIndex)}
            y1={padding.top}
            y2={height - padding.bottom}
            className="iwf-chart-focus-line"
          />

          {series.map((item) => {
            const points = item.values.map((value, index) => ({ x: xFor(index), y: yFor(value), value }));
            return (
              <g key={item.key}>
                <path d={buildLinePath(points)} fill="none" stroke={item.color} strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
                {points.map((point, index) => (
                  <circle
                    key={`${item.key}-${labels[index]}`}
                    cx={point.x}
                    cy={point.y}
                    r={index === activeIndex ? 6 : 4}
                    fill={item.color}
                    stroke="#FFFFFF"
                    strokeWidth="2"
                  />
                ))}
              </g>
            );
          })}

          {labels.map((label, index) => (
            <text key={label} x={xFor(index)} y={height - 12} textAnchor="middle" className="iwf-chart-axis-label">
              {label}
            </text>
          ))}

          {labels.map((label, index) => {
            const zoneWidth = labels.length > 1 ? plotWidth / labels.length : plotWidth;
            const x = padding.left + plotWidth * (index / labels.length);
            return (
              <rect
                key={`${label}-zone`}
                x={x}
                y={padding.top}
                width={zoneWidth}
                height={plotHeight}
                fill="transparent"
                className="iwf-chart-hitbox"
                onMouseEnter={() => setActiveIndex(index)}
                onFocus={() => setActiveIndex(index)}
                tabIndex={0}
              />
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function InteractiveGroupedBarChart({ labels, series, format = "percent", defaultIndex = 0 }) {
  const [activeIndex, setActiveIndex] = useState(defaultIndex);
  const width = 620;
  const height = 250;
  const padding = { top: 20, right: 16, bottom: 40, left: 16 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const step = plotWidth / labels.length;
  const groupWidth = step * 0.68;
  const barWidth = groupWidth / series.length;
  const maxValue = clampChartMax(
    Math.max(...series.flatMap((item) => item.values.filter((value) => value != null))) * 1.15,
  );
  const yFor = (value) => padding.top + plotHeight - (value / maxValue) * plotHeight;
  const gridValues = Array.from({ length: 4 }, (_, index) => (maxValue / 3) * index);
  const tooltipLeft = ((padding.left + step * activeIndex + step / 2) / width) * 100;
  const tooltipTop = (Math.min(...series.map((item) => yFor(item.values[activeIndex]))) / height) * 100;

  return (
    <div className="iwf-chart-shell">
      <div className="iwf-chart-summary">
        <div className="iwf-chart-stage">{labels[activeIndex]}</div>
        <div className="iwf-chart-legend">
          {series.map((item) => (
            <div key={item.key} className="iwf-chart-legend-item">
              <span className="iwf-chart-swatch" style={{ background: item.color }} />
              <span>{item.label}</span>
              <strong className="iwf-chart-legend-value">{formatChartValue(item.values[activeIndex], format)}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="iwf-chart-plot">
        <div className="iwf-chart-tooltip" style={{ left: `${tooltipLeft}%`, top: `${tooltipTop}%` }}>
          <div className="iwf-chart-tooltip-title">{labels[activeIndex]}</div>
          {series.map((item) => (
            <div key={`${item.key}-${labels[activeIndex]}`} className="iwf-chart-tooltip-row">
              <span className="iwf-chart-swatch" style={{ background: item.color }} />
              <span>{item.label}</span>
              <strong>{formatChartValue(item.values[activeIndex], format)}</strong>
            </div>
          ))}
        </div>

        <svg viewBox={`0 0 ${width} ${height}`} className="iwf-chart-svg" role="img" aria-label="Synthetic grouped bar chart">
          {gridValues.map((value) => (
            <line
              key={value}
              x1={padding.left}
              x2={width - padding.right}
              y1={yFor(value)}
              y2={yFor(value)}
              className="iwf-chart-grid-line"
            />
          ))}

          {labels.map((label, labelIndex) => {
            const groupX = padding.left + step * labelIndex + (step - groupWidth) / 2;
            return (
              <g key={label}>
                {series.map((item, itemIndex) => {
                  const value = item.values[labelIndex];
                  const x = groupX + itemIndex * barWidth;
                  const y = yFor(value);
                  const barHeight = plotHeight - (y - padding.top);
                  const active = labelIndex === activeIndex;
                  return (
                    <rect
                      key={`${item.key}-${label}`}
                      x={x + 4}
                      y={y}
                      width={barWidth - 8}
                      height={barHeight}
                      rx="10"
                      fill={item.color}
                      opacity={active ? 1 : 0.78}
                    />
                  );
                })}

                <text x={padding.left + step * labelIndex + step / 2} y={height - 12} textAnchor="middle" className="iwf-chart-axis-label">
                  {label}
                </text>

                <rect
                  x={padding.left + step * labelIndex}
                  y={padding.top}
                  width={step}
                  height={plotHeight}
                  fill="transparent"
                  className="iwf-chart-hitbox"
                  onMouseEnter={() => setActiveIndex(labelIndex)}
                  onFocus={() => setActiveIndex(labelIndex)}
                  tabIndex={0}
                />
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function InteractiveComboChart({ labels, actual, forecast, margin, defaultIndex = labels.length - 1 }) {
  const [activeIndex, setActiveIndex] = useState(defaultIndex);
  const width = 620;
  const height = 250;
  const padding = { top: 20, right: 16, bottom: 40, left: 16 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const step = plotWidth / labels.length;
  const barWidth = step * 0.42;
  const barValues = [...actual.filter((value) => value != null), ...forecast.filter((value) => value != null)];
  const maxBar = clampChartMax(Math.max(...barValues, 0) * 1.18);
  const minBar = Math.min(...barValues, 0);
  const marginMin = Math.min(...margin, 0);
  const marginMax = clampChartMax(Math.max(...margin) * 1.15);
  const yForBar = (value) => padding.top + ((maxBar - value) / (maxBar - minBar || 1)) * plotHeight;
  const yForMargin = (value) => padding.top + ((marginMax - value) / (marginMax - marginMin || 1)) * plotHeight;
  const zeroLineY = yForBar(0);
  const tooltipLeft = ((padding.left + step * activeIndex + step / 2) / width) * 100;
  const tooltipTop =
    (Math.min(
      yForMargin(margin[activeIndex]),
      actual[activeIndex] != null ? yForBar(actual[activeIndex]) : zeroLineY,
      forecast[activeIndex] != null ? yForBar(forecast[activeIndex]) : zeroLineY,
    ) /
      height) *
    100;

  return (
    <div className="iwf-chart-shell">
      <div className="iwf-chart-summary">
        <div className="iwf-chart-stage">{labels[activeIndex]}</div>
        <div className="iwf-chart-legend">
          <div className="iwf-chart-legend-item">
            <span className="iwf-chart-swatch" style={{ background: "#6B6C72" }} />
            <span>Actual EBITDA</span>
            <strong className="iwf-chart-legend-value">{formatChartValue(actual[activeIndex], "currency")}</strong>
          </div>
          <div className="iwf-chart-legend-item">
            <span className="iwf-chart-swatch" style={{ background: "#236CFF" }} />
            <span>Forecast EBITDA</span>
            <strong className="iwf-chart-legend-value">{formatChartValue(forecast[activeIndex], "currency")}</strong>
          </div>
          <div className="iwf-chart-legend-item">
            <span className="iwf-chart-swatch iwf-chart-swatch-line" style={{ background: "#7FD000" }} />
            <span>EBITDA margin</span>
            <strong className="iwf-chart-legend-value">{formatChartValue(margin[activeIndex], "percent")}</strong>
          </div>
        </div>
      </div>

      <div className="iwf-chart-plot">
        <div className="iwf-chart-tooltip" style={{ left: `${tooltipLeft}%`, top: `${tooltipTop}%` }}>
          <div className="iwf-chart-tooltip-title">{labels[activeIndex]}</div>
          <div className="iwf-chart-tooltip-row">
            <span className="iwf-chart-swatch" style={{ background: "#6B6C72" }} />
            <span>Actual EBITDA</span>
            <strong>{formatChartValue(actual[activeIndex], "currency")}</strong>
          </div>
          <div className="iwf-chart-tooltip-row">
            <span className="iwf-chart-swatch" style={{ background: "#236CFF" }} />
            <span>Forecast EBITDA</span>
            <strong>{formatChartValue(forecast[activeIndex], "currency")}</strong>
          </div>
          <div className="iwf-chart-tooltip-row">
            <span className="iwf-chart-swatch iwf-chart-swatch-line" style={{ background: "#7FD000" }} />
            <span>EBITDA margin</span>
            <strong>{formatChartValue(margin[activeIndex], "percent")}</strong>
          </div>
        </div>

        <svg viewBox={`0 0 ${width} ${height}`} className="iwf-chart-svg" role="img" aria-label="Synthetic EBITDA combo chart">
          <line x1={padding.left} x2={width - padding.right} y1={zeroLineY} y2={zeroLineY} className="iwf-chart-focus-line" />

          {labels.map((label, index) => {
            const centerX = padding.left + step * index + step / 2;
            const actualValue = actual[index];
            const forecastValue = forecast[index];
            const actualY = actualValue == null ? zeroLineY : yForBar(actualValue);
            const forecastY = forecastValue == null ? zeroLineY : yForBar(forecastValue);
            const actualHeight = actualValue == null ? 0 : Math.abs(zeroLineY - actualY);
            const forecastHeight = forecastValue == null ? 0 : Math.abs(zeroLineY - forecastY);
            return (
              <g key={label}>
                {actualValue != null ? (
                  <rect
                    x={centerX - barWidth / 2}
                    y={Math.min(actualY, zeroLineY)}
                    width={barWidth}
                    height={actualHeight}
                    rx="10"
                    fill="#6B6C72"
                    opacity={index === activeIndex ? 1 : 0.82}
                  />
                ) : null}
                {forecastValue != null ? (
                  <rect
                    x={centerX - barWidth / 2}
                    y={Math.min(forecastY, zeroLineY)}
                    width={barWidth}
                    height={forecastHeight}
                    rx="10"
                    fill="#236CFF"
                    opacity={index === activeIndex ? 1 : 0.9}
                  />
                ) : null}
                <text x={centerX} y={height - 12} textAnchor="middle" className="iwf-chart-axis-label">
                  {label}
                </text>
                <rect
                  x={padding.left + step * index}
                  y={padding.top}
                  width={step}
                  height={plotHeight}
                  fill="transparent"
                  className="iwf-chart-hitbox"
                  onMouseEnter={() => setActiveIndex(index)}
                  onFocus={() => setActiveIndex(index)}
                  tabIndex={0}
                />
              </g>
            );
          })}

          <path
            d={buildLinePath(
              margin.map((value, index) => ({
                x: padding.left + step * index + step / 2,
                y: yForMargin(value),
              })),
            )}
            fill="none"
            stroke="#7FD000"
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {margin.map((value, index) => (
            <circle
              key={`${labels[index]}-margin`}
              cx={padding.left + step * index + step / 2}
              cy={yForMargin(value)}
              r={index === activeIndex ? 6 : 4}
              fill="#7FD000"
              stroke="#FFFFFF"
              strokeWidth="2"
            />
          ))}
        </svg>
      </div>
    </div>
  );
}

export function InteractiveSingleLineChart({ labels, values, format = "percent", defaultIndex = labels.length - 1 }) {
  const [activeIndex, setActiveIndex] = useState(defaultIndex);
  const width = 620;
  const height = 250;
  const padding = { top: 20, right: 16, bottom: 40, left: 16 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const step = labels.length > 1 ? plotWidth / (labels.length - 1) : plotWidth;
  const maxValue = clampChartMax(Math.max(...values) * 1.1);
  const xFor = (index) => padding.left + step * index;
  const yFor = (value) => padding.top + plotHeight - (value / maxValue) * plotHeight;
  const tooltipLeft = (xFor(activeIndex) / width) * 100;
  const tooltipTop = (yFor(values[activeIndex]) / height) * 100;

  return (
    <div className="iwf-chart-shell">
      <div className="iwf-chart-summary">
        <div className="iwf-chart-stage">{labels[activeIndex]}</div>
        <div className="iwf-chart-legend">
          <div className="iwf-chart-legend-item">
            <span className="iwf-chart-swatch iwf-chart-swatch-line" style={{ background: "#236CFF" }} />
            <span>Rule of 40</span>
            <strong className="iwf-chart-legend-value">{formatChartValue(values[activeIndex], format)}</strong>
          </div>
        </div>
      </div>

      <div className="iwf-chart-plot">
        <div className="iwf-chart-tooltip" style={{ left: `${tooltipLeft}%`, top: `${tooltipTop}%` }}>
          <div className="iwf-chart-tooltip-title">{labels[activeIndex]}</div>
          <div className="iwf-chart-tooltip-row">
            <span className="iwf-chart-swatch iwf-chart-swatch-line" style={{ background: "#236CFF" }} />
            <span>Rule of 40</span>
            <strong>{formatChartValue(values[activeIndex], format)}</strong>
          </div>
        </div>

        <svg viewBox={`0 0 ${width} ${height}`} className="iwf-chart-svg" role="img" aria-label="Synthetic rule of 40 chart">
          <path
            d={buildLinePath(values.map((value, index) => ({ x: xFor(index), y: yFor(value) })))}
            fill="none"
            stroke="#236CFF"
            strokeWidth="4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          <line x1={padding.left} x2={width - padding.right} y1={yFor(40)} y2={yFor(40)} className="iwf-chart-threshold" />

          {values.map((value, index) => (
            <g key={labels[index]}>
              <circle
                cx={xFor(index)}
                cy={yFor(value)}
                r={index === activeIndex ? 7 : 5}
                fill="#236CFF"
                stroke="#FFFFFF"
                strokeWidth="2"
              />
              <text x={xFor(index)} y={height - 12} textAnchor="middle" className="iwf-chart-axis-label">
                {labels[index]}
              </text>
              <rect
                x={padding.left + (plotWidth / labels.length) * index}
                y={padding.top}
                width={plotWidth / labels.length}
                height={plotHeight}
                fill="transparent"
                className="iwf-chart-hitbox"
                onMouseEnter={() => setActiveIndex(index)}
                onFocus={() => setActiveIndex(index)}
                tabIndex={0}
              />
            </g>
          ))}
        </svg>
      </div>
    </div>
  );
}
