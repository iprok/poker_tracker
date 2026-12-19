<template>
  <section class="flex flex-col items-center gap-4 py-16 text-center">
    <p class="text-5xl font-extrabold text-gold tabular-nums">404</p>
    <h2 class="text-2xl font-bold text-balance">{{ $t('nav.notFound.heading') }}</h2>
    <RouterLink
      to="/"
      class="mt-2 inline-flex min-h-12 items-center justify-center rounded-xl bg-primary px-6 font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
    >
      {{ $t('nav.notFound.toGame') }}
    </RouterLink>
  </section>
</template>
