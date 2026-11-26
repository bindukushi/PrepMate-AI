import { createContext, useCallback, useContext, useMemo, useState } from "react";

const SessionContext = createContext(null);

/**
 * Keeps the answers you submit while the page is open.
 * This is NOT saved anywhere: refreshing the page clears it.
 * Phase 5 replaces this with real database history.
 */
export function SessionProvider({ children }) {
  const [attempts, setAttempts] = useState([]); // newest first

  const addAttempt = useCallback((attempt) => {
    const entry = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      createdAt: new Date().toISOString(),
      ...attempt,
    };
    setAttempts((previous) => [entry, ...previous]);
  }, []);

  const clearAttempts = useCallback(() => setAttempts([]), []);

  const stats = useMemo(() => {
    const total = attempts.length;
    const average = total
      ? attempts.reduce((sum, item) => sum + item.result.score, 0) / total
      : null;

    const byTopic = new Map();
    for (const item of attempts) {
      const entry = byTopic.get(item.topicId) ?? {
        topicId: item.topicId,
        name: item.topicName,
        sum: 0,
        count: 0,
      };
      entry.sum += item.result.score;
      entry.count += 1;
      byTopic.set(item.topicId, entry);
    }

    const topics = [...byTopic.values()]
      .map((entry) => ({
        topicId: entry.topicId,
        name: entry.name,
        count: entry.count,
        average: entry.sum / entry.count,
      }))
      .sort((a, b) => b.average - a.average);

    const trend = [...attempts].reverse().map((item, index) => ({
      label: `#${index + 1}`,
      score: item.result.score,
      topic: item.topicName,
    }));

    return {
      total,
      average,
      topics,
      strongest: topics[0] ?? null,
      weakest: topics.length > 1 ? topics[topics.length - 1] : null,
      trend,
    };
  }, [attempts]);

  const value = useMemo(
    () => ({ attempts, addAttempt, clearAttempts, stats }),
    [attempts, addAttempt, clearAttempts, stats]
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const context = useContext(SessionContext);
  if (!context) throw new Error("useSession must be used inside SessionProvider");
  return context;
}