import { useEffect, useState } from 'react'
import { useSession } from '../context/AuthContext'

export function useResource<T>(path: string) {
  const { call } = useSession()
  const [result, setResult] = useState<{ path: string; data?: T; error?: string }>()
  const [version, setVersion] = useState(0)
  useEffect(() => {
    const abort = new AbortController()
    call<T>(path, { signal: abort.signal })
      .then(data => { if (!abort.signal.aborted) setResult({ path, data }) })
      .catch(error => { if (!abort.signal.aborted) setResult({ path, error: error.message }) })
    return () => abort.abort()
  }, [call, path, version])
  return {
    data: result?.path === path ? result.data : undefined,
    error: result?.path === path ? result.error : undefined,
    loading: result?.path !== path,
    reload: () => { setResult(undefined); setVersion(value => value + 1) },
  }
}
