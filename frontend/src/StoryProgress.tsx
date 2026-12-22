import { useEffect, useEffectEvent, useState } from "react";

type Props = {
  index: number;
  count: number;
  paused: boolean;
  duration: number;
  onComplete: () => void;
};

// The parent keys the strip by slide. Only the strip re-renders on a timer tick.
export function StoryProgress({
  index,
  count,
  paused,
  duration,
  onComplete,
}: Props) {
  const [progress, setProgress] = useState(0);
  const last = index === count - 1;
  const finish = useEffectEvent(onComplete);
  useEffect(() => {
    if (paused || last) return;
    const id = setInterval(
      () => setProgress((value) => value + 1),
      duration / 100,
    );
    return () => clearInterval(id);
  }, [paused, last, duration]);
  useEffect(() => {
    if (progress >= 100 && !paused && !last) finish();
  }, [progress, paused, last]);
  return (
    <div
      className="flex gap-1"
      aria-label={`Slide ${index + 1} of ${count}`}
      role="img"
    >
      {Array.from({ length: count }, (_, j) => (
        <div className="track" key={j}>
          <div
            style={{
              width:
                (j < index || last ? 100 : j === index ? progress : 0) + "%",
            }}
          />
        </div>
      ))}
    </div>
  );
}
