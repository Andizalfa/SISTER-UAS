import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution'; // <--- Kunci utama untuk membaca counter global K6

export const options = {
  scenarios: {
    uas_stress_test: {
      executor: 'shared-iterations',
      vus: 50,
      iterations: 20000,
      maxDuration: '10m',
    },
  },
};

export default function () {
  // Ambil nomor urut request global (0 sampai 19.999)
  const currentIter = exec.scenario.iterationInTest; 
  
  let eventIdNum;
  
  // LOGIKA MATEMATIKA 30% DUPLIKAT:
  // Total 20.000 request = 14.000 Unik (70%) + 6.000 Duplikat (30%)
  if (currentIter < 14000) {
    // 14.000 data pertama akan mendapat ID baru yang unik (0 - 13999)
    eventIdNum = currentIter;
  } else {
    // 6.000 data terakhir akan mengulang ID yang sudah ada (0 - 5999)
    eventIdNum = currentIter - 14000;
  }

  const eventId = `trx-${eventIdNum}`;
  
  // Variasi topik agar statistik terlihat ramai dan realistis
  const topics = ['payment_gateway', 'auth_service', 'email_service', 'user_action'];
  const topic = topics[currentIter % topics.length];

const url = 'http://host.docker.internal:8080/publish';
  const payload = JSON.stringify({
    topic: topic,
    event_id: eventId,
    timestamp: new Date().toISOString(),
    source: 'k6_stress_test',
    payload: {
      amount: Math.floor(Math.random() * 100000) + 1000,
      currency: 'IDR'
    }
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
    },
  };

  const res = http.post(url, payload, params);

  check(res, {
    'status is 200/201': (r) => r.status === 200 || r.status === 201,
  });
}