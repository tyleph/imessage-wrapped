import { num } from "./api";

type Props = {
  months: { name: string; count: number }[];
  selected: number;
  onSelect?: (index: number) => void;
};

export function MonthBars({ months, selected, onSelect }: Props) {
  const peak = Math.max(1, ...months.map((m) => m.count));
  return (
    <div className="month-chart">
      {months.map(({ name, count }, i) => {
        const label = name + " · " + num(count) + " messages";
        const bar = (
          <>
            <i
              style={{
                height: count
                  ? Math.max(2, Math.round((68 * count) / peak))
                  : 0,
                animationDelay: i * 35 + "ms",
              }}
            />
            {name}
          </>
        );
        return onSelect ? (
          <button
            key={name}
            aria-pressed={selected === i}
            aria-label={label}
            onClick={() => onSelect(i)}
          >
            {bar}
          </button>
        ) : (
          <span
            key={name}
            data-selected={selected === i}
            aria-label={label}
            role="img"
          >
            {bar}
          </span>
        );
      })}
    </div>
  );
}
