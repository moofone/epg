import pLimit from 'p-limit'

export class SiteQueue {
  private readonly limit: ReturnType<typeof pLimit>
  private readonly lanes = new Map<string, ReturnType<typeof pLimit>>()
  private readonly paused = new Set<string>()

  constructor(maxConnections: number, private readonly paced: boolean) {
    this.limit = pLimit(maxConnections)
  }

  run(site: string, job: (paused: boolean) => Promise<void>): Promise<void> {
    if (!this.paced) return this.limit(() => job(false))

    // Wait for the site's own lane before occupying a global connection.
    const lane = this.lanes.get(site) ?? pLimit(1)
    this.lanes.set(site, lane)
    return lane(() => this.limit(() => job(this.paused.has(site))))
  }

  pauseOnLimit(site: string, error: Error & { response?: { status?: number } }): boolean {
    if (!this.paced || this.paused.has(site)) return false
    const status = error.response?.status
    if (status !== undefined ? status !== 429 : !/(?:status code|HTTP) 429\b/i.test(error.message)) {
      return false
    }
    this.paused.add(site)
    return true
  }
}
