<script setup lang="ts">
/**
 * Intizom belgisi — "Nihol": har kuni o'sib boradigan odat.
 * Brend ranglari ikkala mavzuda ham bir xil (belgi doim tanilsin).
 */
withDefaults(defineProps<{ size?: 'sm' | 'lg'; animated?: boolean }>(), { size: 'sm', animated: false })
</script>

<template>
  <div class="flex items-center gap-2.5">
    <svg
      viewBox="0 0 64 64"
      class="logo shrink-0 shadow-soft"
      :class="[size === 'lg' ? 'size-12 rounded-2xl' : 'size-9 rounded-xl', { grow: animated }]"
      aria-hidden="true"
    >
      <rect width="64" height="64" rx="18" fill="#4F8A73" />
      <path class="stem" d="M32 49V31" stroke="#fff" stroke-width="5" stroke-linecap="round" />
      <path class="leaf left" d="M31 37C23 37 18.5 31.5 18.5 24.5C26 24.5 31 29 31 37Z" fill="#fff" fill-opacity="0.85" />
      <path class="leaf right" d="M33 32C33 23.5 38.5 17 46 17C46 25.5 40.5 32 33 32Z" fill="#F2B68E" />
    </svg>
    <span class="font-extrabold tracking-tight" :class="size === 'lg' ? 'text-2xl' : 'text-lg'">Intizom</span>
  </div>
</template>

<style scoped>
/* Ixtiyoriy: nihol pastdan o'sib chiqadi, barglar ochiladi */
.grow .stem {
  stroke-dasharray: 18;
  animation: stem 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) backwards;
}
.grow .leaf {
  transform-box: fill-box;
  animation: leaf 0.55s cubic-bezier(0.3, 1.5, 0.5, 1) backwards;
}
.grow .leaf.left {
  transform-origin: 100% 100%;
  animation-delay: 0.35s;
}
.grow .leaf.right {
  transform-origin: 0% 100%;
  animation-delay: 0.5s;
}
@keyframes stem {
  from {
    stroke-dashoffset: 18;
  }
}
@keyframes leaf {
  from {
    transform: scale(0);
  }
}
/* Ustiga kelinganda o'ng barg yengil tebranadi */
.logo:hover .leaf.right {
  transform-box: fill-box;
  transform-origin: 0% 100%;
  animation: sway 0.8s ease-in-out;
}
@keyframes sway {
  40% {
    transform: rotate(-10deg);
  }
  70% {
    transform: rotate(5deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .grow .stem,
  .grow .leaf,
  .logo:hover .leaf.right {
    animation: none;
  }
}
</style>
