export function status(lastSeen: string, now: number): 'reporting' | 'silent' {
  return now - Date.parse(lastSeen) < 10_000 ? 'reporting' : 'silent';
}
