<script setup>
import { computed } from 'vue';
import { useRoute } from 'vue-router';

const tabs = [
  { label: '定海神针', to: '/tuner', name: 'tuner' },
  { label: '音阶爬坡', to: '/piano', name: 'piano' },
  { label: 'K歌实战', to: '/game', name: 'game' },
];

const route = useRoute();

const activeIndex = computed(() => {
  const found = tabs.findIndex(t => t.name === route.name);
  return found >= 0 ? found : 0;
});

const sliderStyle = computed(() => ({
  transform: `translateX(${activeIndex.value * 100}%)`,
  width: `${100 / tabs.length}%`,
}));
</script>

<template>
  <nav class="nav-shell glass-panel">
    <div class="nav-track">
      <div class="nav-slider" :style="sliderStyle"></div>
      <RouterLink
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="nav-item"
        :class="{ active: route.name === tab.name }"
      >
        {{ tab.label }}
      </RouterLink>
    </div>
  </nav>
</template>

<style scoped>
.nav-shell {
  padding: 8px;
  border-radius: 18px;
  position: relative;
  overflow: hidden;
  margin: 8px 0 10px;
}

.nav-track {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  align-items: center;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(76, 201, 240, 0.25);
  border-radius: 14px;
  overflow: hidden;
}

.nav-slider {
  position: absolute;
  top: 0;
  left: 0;
  height: 100%;
  background: linear-gradient(135deg, rgba(76, 201, 240, 0.3), rgba(255, 64, 129, 0.25));
  box-shadow: 0 0 24px rgba(76, 201, 240, 0.35);
  backdrop-filter: blur(6px);
  transition: transform 0.25s ease, width 0.25s ease;
  border-radius: 12px;
  pointer-events: none;
}

.nav-item {
  position: relative;
  padding: 12px 10px;
  text-align: center;
  color: #cddcfe;
  font-weight: 600;
  letter-spacing: 0.2px;
  text-decoration: none;
  z-index: 1;
  transition: color 0.2s ease, text-shadow 0.2s ease;
}

.nav-item:hover {
  color: #ffffff;
  text-shadow: 0 0 6px rgba(76, 201, 240, 0.8);
}

.nav-item.active {
  color: #fff;
  text-shadow: 0 0 8px rgba(76, 201, 240, 0.9);
}
@media (max-width: 640px) {
  .nav-shell {
  padding: 0px;
  border-radius: 18px;
  position: relative;
  overflow: hidden;
  margin: 0px;
}
.nav-item{
  padding: 5px 10px;
}
}
</style>
