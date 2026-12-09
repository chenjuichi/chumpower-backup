
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

const stackRef = ref(null)
let ctx

const cards = [
  {
    id: '01',
    title: 'Creative Design',
    description: '探索充滿創意的視覺設計。',
    color: '#2563eb',
    icon: '✦'
  },
  {
    id: '02',
    title: 'Motion Experience',
    description: '透過 GSAP 打造流暢的互動動畫。',
    color: '#0f766e',
    icon: '◈'
  },
  {
    id: '03',
    title: 'Modern Technology',
    description: '結合 Vue 3 與現代前端技術。',
    color: '#9333ea',
    icon: '⬡'
  },
  {
    id: '04',
    title: 'Future Experience',
    description: '讓每一次捲動都成為獨特體驗。',
    color: '#ea580c',
    icon: '✳'
  }
]

onMounted(() => {
  ctx = gsap.context(() => {
    const elements = gsap.utils.toArray('.stack-card')

    elements.forEach((card, index) => {
      if (index === elements.length - 1) return

      const nextCard = elements[index + 1]

      gsap.to(card, {
        scale: 0.88,
        filter: 'brightness(0.65)',
        ease: 'none',
        scrollTrigger: {
          trigger: nextCard,
          start: 'top bottom',
          end: 'top 12%',
          scrub: true,
          invalidateOnRefresh: true
          // markers: true
        }
      })
    })
  }, stackRef.value)

  ScrollTrigger.refresh()
})

onUnmounted(() => {
  ctx?.revert()
})
</script>

<template>
  <main ref="stackRef" class="demo-page">
    <section class="hero">
      <div class="eyebrow">GSAP + VUE 3</div>
      <h1>STICKY<br />CARD STACK</h1>
      <p>向下捲動，探索卡片堆疊動畫</p>
      <div class="scroll-hint">SCROLL DOWN ↓</div>
    </section>

    <section class="stack-section">
      <article
        v-for="card in cards"
        :key="card.id"
        class="stack-card"
        :style="{ backgroundColor: card.color }"
      >
        <div class="card-content">
          <div class="card-top">
            <span>GSAP EXPERIMENT</span>
            <span>{{ card.id }} / 04</span>
          </div>

          <div class="card-center">
            <div class="card-icon">{{ card.icon }}</div>
            <h2>{{ card.title }}</h2>
            <p>{{ card.description }}</p>
          </div>

          <div class="card-bottom">
            <span>SCROLL TO EXPLORE</span>
            <span>↗</span>
          </div>
        </div>
      </article>
    </section>

    <section class="outro">
      <h2>THE END.</h2>
      <p>向上捲動，可以反向觀看整個動畫。</p>
    </section>
  </main>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.demo-page {
  background: #101014;
  color: white;
  min-height: 100vh;
}

.hero,
.outro {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 24px;
}

.eyebrow {
  letter-spacing: 6px;
  font-size: 13px;
  color: #aaa;
}

.hero h1 {
  font-size: clamp(48px, 9vw, 130px);
  line-height: 0.95;
  letter-spacing: -4px;
  margin: 30px 0;
}

.hero p,
.outro p {
  color: #aaa;
  font-size: 18px;
}

.scroll-hint {
  margin-top: 70px;
  font-size: 12px;
  letter-spacing: 4px;
}

.stack-section {
  position: relative;
  padding: 0 5vw 15vh;
}

.stack-card {
  position: sticky;
  top: 12vh;
  height: 72vh;
  min-height: 420px;
  width: 100%;
  margin-bottom: 20vh;
  border-radius: 28px;
  overflow: hidden;
  transform-origin: center top;
  box-shadow: 0 20px 65px rgba(0, 0, 0, 0.3);
}

.card-content {
  height: 100%;
  padding: clamp(24px, 4vw, 60px);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.card-top,
.card-bottom {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  letter-spacing: 2px;
}

.card-center {
  text-align: center;
}

.card-icon {
  font-size: 70px;
  margin-bottom: 20px;
}

.card-center h2 {
  font-size: clamp(34px, 6vw, 80px);
  margin: 0 0 20px;
  line-height: 1.1;
}

.card-center p {
  font-size: clamp(16px, 2vw, 22px);
  opacity: 0.85;
}

.outro h2 {
  font-size: clamp(60px, 10vw, 140px);
  margin: 0;
}

@media (max-width: 600px) {
  .stack-section {
    padding-left: 16px;
    padding-right: 16px;
  }

  .stack-card {
    height: 65vh;
    min-height: 360px;
    top: 12vh;
    margin-bottom: 20vh;
  }

  .card-icon {
    font-size: 48px;
  }
}
</style>
