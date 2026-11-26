import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../api/client.js";

/**
 * Runs an async loader when the component appears (and when the loader changes).
 * The loader must be a stable function: define it outside the component or wrap it in useCallback.
 */
export default function useAsync(loader) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState((previous) => ({ ...previous, loading: true, error: "" }));

    loader()
      .then((data) => {
        if (!cancelled) setState({ data, loading: false, error: "" });
      })
      .catch((error) => {
        if (!cancelled) setState({ data: null, loading: false, error: getErrorMessage(error) });
      });

    return () => {
      cancelled = true;
    };
  }, [loader, reloadKey]);

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { ...state, reload };
}