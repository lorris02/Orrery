const LEAKED =
  'This password was found in a data breach, so other people can guess it. Choose a different one.'

export async function errorFor(response, texts, fallback) {
  if (response.status === 422) {
    const body = await response.json().catch(() => null)
    if (body?.detail?.[0]?.type === 'leaked_password') return LEAKED
  }
  return texts[response.status] ?? fallback
}
