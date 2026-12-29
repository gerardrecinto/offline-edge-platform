<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import { status } from './status';

interface Device { device_id: string; readings: number; last_seen: string; temp_c: number; volts: number }
interface Alert { device_id: string; seq: number; rule: string; value: number }
interface Answer { mode: string; answer: string; sources: string[] }

const demo = import.meta.env.VITE_DEMO === 'true';
const devices = ref<Device[]>([]);
const alerts = ref<Alert[]>([]);
const question = ref('station stopped reporting');
const answer = ref<Answer | null>(null);
const error = ref('');
const now = ref(Date.now());
let timer: number | undefined;

async function json<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json() as Promise<T>;
}
async function load() {
  try {
    if (demo) {
      const s = await json<{ taken: number; devices: Device[]; alerts: Alert[] }>('./snapshot.json');
      [devices.value, alerts.value, now.value] = [s.devices, s.alerts, s.taken];
    } else {
      [devices.value, alerts.value] = await Promise.all([json<Device[]>('/api/devices'), json<Alert[]>('/api/alerts')]);
      now.value = Date.now();
    }
    error.value = '';
  } catch (e) {
    error.value = String(e);
  }
}
async function ask() {
  answer.value = await json<Answer>('/api/assist', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: question.value }),
  });
}
onMounted(() => { load(); if (!demo) timer = window.setInterval(load, 2000); });
onUnmounted(() => window.clearInterval(timer));
</script>

<template>
  <main>
    <h1>Offline Edge Platform</h1>
    <p class="note">Synthetic field stations.<span v-if="demo"> This page replays data recorded from a local run.</span></p>
    <p v-if="error" role="alert">{{ error }}</p>
    <h2>Stations</h2>
    <table>
      <thead><tr><th>station</th><th>state</th><th>readings</th><th>temp °C</th><th>volts</th></tr></thead>
      <tbody>
        <tr v-for="d in devices" :key="d.device_id">
          <td>{{ d.device_id }}</td><td>{{ status(d.last_seen, now) }}</td><td>{{ d.readings }}</td>
          <td>{{ d.temp_c.toFixed(1) }}</td><td>{{ d.volts.toFixed(2) }}</td>
        </tr>
      </tbody>
    </table>
    <h2>Alerts</h2>
    <p v-if="!alerts.length">None yet.</p>
    <ul><li v-for="a in alerts.slice(0, 8)" :key="a.device_id + a.seq + a.rule">{{ a.device_id }}: {{ a.rule }} {{ a.value.toFixed(1) }} (reading {{ a.seq }})</li></ul>
    <template v-if="!demo">
      <h2>Ask the runbooks</h2>
      <form @submit.prevent="ask">
        <label>Question <input v-model="question" maxlength="500" size="40" /></label>
        <button>Ask</button>
      </form>
      <section v-if="answer" aria-live="polite">
        <pre>{{ answer.answer }}</pre>
        <p>Mode: {{ answer.mode }}. Sources: {{ answer.sources.join(', ') || 'none' }}</p>
      </section>
    </template>
  </main>
</template>

<style>
body { font-family: system-ui, sans-serif; color: #111; margin: 0; }
main { max-width: 760px; margin: 0 auto; padding: 24px 16px; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ccc; padding: 6px 8px; text-align: left; }
pre { white-space: pre-wrap; background: #f4f4f4; padding: 12px; }
.note { background: #fff1c2; padding: 8px 12px; border-radius: 6px; }
</style>
