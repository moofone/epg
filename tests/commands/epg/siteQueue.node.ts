// node -r @swc-node/register --test tests/commands/epg/siteQueue.node.ts
import { it } from 'node:test'
import assert from 'node:assert/strict'
import { SiteQueue } from '../../../scripts/commands/epg/siteQueue'

it('serializes one site while another makes progress and only pauses the limited site', async () => {
  const queue = new SiteQueue(2, true)
  const events: string[] = []
  await Promise.all(['A', 'A', 'B'].map(site => queue.run(site, async paused => {
    events.push(`${site}:${paused}`)
    if (site === 'A' && !paused) {
      await new Promise(resolve => setTimeout(resolve, 10))
      assert.equal(queue.pauseOnLimit(site, new Error('Request failed with status code 429')), true)
    }
  })))
  assert.deepEqual(events, ['A:false', 'B:false', 'A:true'])
  await queue.run('B', async paused => { assert.equal(paused, false) })
})

it('respects the global limit and ignores unrelated numbers', async () => {
  const queue = new SiteQueue(1, true)
  assert.equal(queue.pauseOnLimit('A', new Error('error on id 429')), false)
  let busy = false
  await Promise.all(['A', 'B'].map(site => queue.run(site, async () => {
    assert.equal(busy, false)
    busy = true
    await Promise.resolve()
    busy = false
  })))
})

it('only pauses on explicit opt-in', () => {
  const error = Object.assign(new Error(), { response: { status: 429 } })
  assert.equal(new SiteQueue(1, false).pauseOnLimit('A', error), false)
  assert.equal(new SiteQueue(1, true).pauseOnLimit('A', error), true)
})
