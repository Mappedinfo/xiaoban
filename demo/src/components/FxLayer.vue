<script setup>
// 落叶 + 精灵萤火特效层(移植自 Mac 版 effects.js,Canvas 实现)
import { onMounted, onUnmounted, ref } from 'vue'

const canvas = ref(null)
let cleanup = () => {}

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const ctx = canvas.value.getContext('2d')
  let W = 0, H = 0, raf = 0
  const rand = (a, b) => a + Math.random() * (b - a)

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    W = window.innerWidth; H = window.innerHeight
    canvas.value.width = W * dpr; canvas.value.height = H * dpr
    canvas.value.style.width = W + 'px'; canvas.value.style.height = H + 'px'
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  }
  resize()
  window.addEventListener('resize', resize)

  const LEAF_COLORS = ['#3d8f63', '#57b87f', '#8fd0a5', '#6fbf8f', '#c9a86a']
  class Leaf {
    constructor() { this.reset(true) }
    reset(scatter) {
      this.x = rand(-20, W + 20)
      this.y = scatter ? rand(-H, H) : rand(-60, -20)
      this.size = rand(9, 19)
      this.vy = rand(0.35, 0.85)
      this.swayAmp = rand(18, 46)
      this.swaySpeed = rand(0.0006, 0.0013)
      this.phase = rand(0, Math.PI * 2)
      this.rot = rand(0, Math.PI * 2)
      this.rotSpeed = rand(-0.012, 0.012)
      this.color = LEAF_COLORS[Math.floor(Math.random() * LEAF_COLORS.length)]
      this.alpha = rand(0.45, 0.85)
      this.drift = 0
    }
    step(t) {
      this.y += this.vy
      this.rot += this.rotSpeed
      this.drift = Math.sin(t * this.swaySpeed + this.phase) * this.swayAmp
      if (this.y > H + 40) this.reset(false)
    }
    draw() {
      const s = this.size
      ctx.save()
      ctx.translate(this.x + this.drift, this.y)
      ctx.rotate(this.rot + Math.sin(this.phase + this.y * 0.01) * 0.4)
      ctx.globalAlpha = this.alpha
      ctx.fillStyle = this.color
      ctx.beginPath()
      ctx.moveTo(0, -s)
      ctx.quadraticCurveTo(s * 0.9, -s * 0.35, 0, s)
      ctx.quadraticCurveTo(-s * 0.9, -s * 0.35, 0, -s)
      ctx.fill()
      ctx.globalAlpha = this.alpha * 0.6
      ctx.strokeStyle = 'rgba(8,22,14,0.5)'
      ctx.lineWidth = 0.8
      ctx.beginPath()
      ctx.moveTo(0, -s * 0.8); ctx.lineTo(0, s * 0.8)
      ctx.stroke()
      ctx.restore()
    }
  }

  class Firefly {
    constructor() { this.reset() }
    reset() {
      this.x = rand(0, W); this.y = rand(0, H)
      this.r = rand(0.8, 2.4)
      this.vx = rand(-0.12, 0.12); this.vy = rand(-0.1, 0.1)
      this.phase = rand(0, Math.PI * 2)
      this.twinkle = rand(0.0008, 0.0022)
      this.gold = Math.random() < 0.22
      this.flare = 0
    }
    step(t) {
      this.x += this.vx + Math.sin(t * 0.0004 + this.phase) * 0.06
      this.y += this.vy + Math.cos(t * 0.0005 + this.phase) * 0.05
      if (this.x < -10) this.x = W + 10
      if (this.x > W + 10) this.x = -10
      if (this.y < -10) this.y = H + 10
      if (this.y > H + 10) this.y = -10
      this.alpha = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(t * this.twinkle * Math.PI * 2 + this.phase))
      if (this.flare > 0) this.flare -= 0.02
      else if (Math.random() < 0.0012) this.flare = 1
    }
    draw() {
      const glow = this.gold ? '255,217,142' : '126,224,176'
      const a = Math.min(1, this.alpha + this.flare * 0.6)
      const r = this.r * (1 + this.flare * 1.6)
      const g = ctx.createRadialGradient(this.x, this.y, 0, this.x, this.y, r * 5)
      g.addColorStop(0, `rgba(${glow},${a})`)
      g.addColorStop(0.4, `rgba(${glow},${a * 0.35})`)
      g.addColorStop(1, `rgba(${glow},0)`)
      ctx.fillStyle = g
      ctx.beginPath(); ctx.arc(this.x, this.y, r * 5, 0, Math.PI * 2); ctx.fill()
      if (this.flare > 0.4) {
        const fl = (this.flare - 0.4) * 14
        ctx.save()
        ctx.globalAlpha = (this.flare - 0.4) * 0.9
        ctx.strokeStyle = `rgba(${glow},0.9)`
        ctx.lineWidth = 0.8
        ctx.beginPath()
        ctx.moveTo(this.x - fl, this.y); ctx.lineTo(this.x + fl, this.y)
        ctx.moveTo(this.x, this.y - fl); ctx.lineTo(this.x, this.y + fl)
        ctx.stroke()
        ctx.restore()
      }
    }
  }

  const leaves = Array.from({ length: 14 }, () => new Leaf())
  const flies = Array.from({ length: 42 }, () => new Firefly())

  function frame(t) {
    ctx.clearRect(0, 0, W, H)
    for (const f of flies) { f.step(t); f.draw() }
    for (const l of leaves) { l.step(t); l.draw() }
    raf = requestAnimationFrame(frame)
  }
  raf = requestAnimationFrame(frame)

  cleanup = () => { cancelAnimationFrame(raf); window.removeEventListener('resize', resize) }
})
onUnmounted(() => cleanup())
</script>

<template>
  <canvas ref="canvas" class="fx" aria-hidden="true"></canvas>
</template>

<style scoped>
.fx{position:fixed;inset:0;z-index:0;pointer-events:none}
</style>
