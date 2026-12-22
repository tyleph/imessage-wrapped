import type { Yearbook, Friend, FriendStory } from "./api";
export function Portrait({ book }: { book: Yearbook }) {
  return (
    <section className="yearbook">
      <small>✦　AI PERSONALITY</small>
      <h2>{book.personality}</h2>
      <p>{book.description}</p>
      <blockquote>{book.roast}</blockquote>
    </section>
  );
}
export function Friendship({
  story,
  friend,
}: {
  story: FriendStory;
  friend: Friend;
}) {
  const months = friend.monthly;
  return (
    <section className="yearbook duo">
      <small>✦　AI FRIENDSHIP STORY</small>
      <h2>{story.title}</h2>
      <p>{story.story}</p>
      {months && (
        <div className="timeline">
          {months.map((n, i) => {
            const label =
              new Date(2000, i, 1).toLocaleString("en-US", { month: "short" }) +
              " · " +
              n +
              " texts";
            return (
              <div key={i} title={label} aria-label={label}>
                <div
                  style={{
                    height:
                      Math.round((62 * n) / Math.max(1, ...months)) + "px",
                  }}
                />
                {"JFMAMJJASOND"[i]}
              </div>
            );
          })}
        </div>
      )}
      <blockquote>{story.roast}</blockquote>
    </section>
  );
}
