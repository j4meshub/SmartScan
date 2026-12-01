import assert from "node:assert/strict";
import test from "node:test";

import {
  fileMimeType,
  secureRandomUuid,
  sha256Blob,
  sha256Bytes,
  uploadResumable,
  uploadResumeKey,
} from "../resumable-upload.js";

class MemoryStorage {
  constructor() { this.values = new Map(); }
  getItem(key) { return this.values.get(key) ?? null; }
  setItem(key, value) { this.values.set(key, value); }
  removeItem(key) { this.values.delete(key); }
}

function fakeFile(contents = "abcdefghij", name = "page.jpg", type = "image/jpeg") {
  const blob = new Blob([contents], {type});
  Object.defineProperties(blob, {
    name: {value: name},
    lastModified: {value: 123456},
  });
  return blob;
}

const hashBlob = async blob => `hash-${blob.size}`;

test("HTTP IP环境缺少randomUUID时使用安全随机字节生成UUIDv4", () => {
  const cryptoWithoutRandomUuid = {
    getRandomValues(bytes) {
      bytes.set(Array.from({length: bytes.length}, (_, index) => index));
      return bytes;
    },
  };
  assert.equal(
    secureRandomUuid(cryptoWithoutRandomUuid),
    "00010203-0405-4607-8809-0a0b0c0d0e0f",
  );
  assert.throws(() => secureRandomUuid({}), /secure_random_unavailable/);
});

test("HTTP IP环境缺少SubtleCrypto时仍计算标准SHA-256", async () => {
  assert.equal(
    sha256Bytes(new TextEncoder().encode("abc")),
    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
  );
  assert.equal(
    await sha256Blob(new Blob(["abc"]), {getRandomValues() {}}),
    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
  );
  assert.equal(
    sha256Bytes(new Uint8Array(1_000_000).fill(0x61)),
    "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0",
  );
});

test("原生Web Crypto可用时仍优先使用原生随机数和摘要", async () => {
  let digestCalls = 0;
  const cryptoImpl = {
    randomUUID: () => "11111111-2222-4333-8444-555555555555",
    subtle: {
      async digest(algorithm, buffer) {
        digestCalls += 1;
        assert.equal(algorithm, "SHA-256");
        assert.equal(new TextDecoder().decode(buffer), "native");
        return new Uint8Array(32).fill(0xab).buffer;
      },
    },
  };
  assert.equal(secureRandomUuid(cryptoImpl), "11111111-2222-4333-8444-555555555555");
  assert.equal(await sha256Blob(new Blob(["native"]), cryptoImpl), "ab".repeat(32));
  assert.equal(digestCalls, 1);
});

test("HTTP IP兼容路径完成项目、哈希、分片和页面创建", async () => {
  const storage = new MemoryStorage();
  const file = fakeFile("browser-http-upload");
  const calls = [];
  let randomSeed = 0;
  const cryptoImpl = {
    getRandomValues(bytes) {
      bytes.fill(randomSeed);
      randomSeed += 1;
      return bytes;
    },
  };
  const request = async (path, options) => {
    calls.push({path, body: options?.body});
    if (path === "/v1/projects") return {id: "project-http"};
    if (path === "/v1/uploads") {
      const body = JSON.parse(options.body);
      assert.equal(body.sha256, "68ae6a7126b1f19ace8bbe8d83abccac2f55e96a5374ea0a6cda30c53f6c7bf5");
      assert.match(body.idempotency_key, /^[0-9a-f]{32}$/);
      return {id: "upload-http", status: "pending", chunk_size: 64, total_chunks: 1, received_chunks: []};
    }
    if (path === "/v1/uploads/upload-http/chunks/0") return {chunk_index: 0};
    if (path === "/v1/uploads/upload-http/complete") return {id: "page-http"};
    throw new Error(`unexpected request: ${path}`);
  };

  assert.deepEqual(await uploadResumable({
    file,
    title: "HTTP IP上传",
    mode: "document",
    request,
    storage,
    cryptoImpl,
  }), {id: "page-http"});
  assert.deepEqual(calls.map(call => call.path), [
    "/v1/projects",
    "/v1/uploads",
    "/v1/uploads/upload-http/chunks/0",
    "/v1/uploads/upload-http/complete",
  ]);
});

test("本地加密前置条件失败时不创建空项目", async () => {
  const requests = [];
  await assert.rejects(uploadResumable({
    file: fakeFile("no-secure-random"),
    title: "不得留下空项目",
    mode: "document",
    request: async path => requests.push(path),
    storage: new MemoryStorage(),
    cryptoImpl: {},
  }), /secure_random_unavailable/);
  assert.deepEqual(requests, []);

  await assert.rejects(uploadResumable({
    file: fakeFile("hash-failure"),
    title: "哈希失败也不建项目",
    mode: "document",
    request: async path => requests.push(path),
    storage: new MemoryStorage(),
    randomUUID: () => "11111111-2222-4333-8444-555555555555",
    hashBlob: async () => { throw new Error("hash_failed"); },
  }), /hash_failed/);
  assert.deepEqual(requests, []);
});

test("断网重试沿用项目与幂等键且不重传已确认分片", async () => {
  const storage = new MemoryStorage();
  const file = fakeFile();
  const storageKey = uploadResumeKey(file, "弱网测试", "document");
  const chunkAttempts = new Map();
  const uploadBodies = [];
  const progress = [];
  let projectCreates = 0;
  let uploadCreates = 0;

  const request = async (path, options) => {
    if (path === "/v1/projects") {
      projectCreates += 1;
      return {id: "project-1"};
    }
    if (path === "/v1/uploads") {
      uploadCreates += 1;
      uploadBodies.push(JSON.parse(options.body));
      return {
        id: "upload-1",
        status: "pending",
        chunk_size: 4,
        total_chunks: 3,
        received_chunks: uploadCreates === 1 ? [] : [0],
      };
    }
    const chunkMatch = path.match(/\/chunks\/(\d+)$/);
    if (chunkMatch) {
      const index = Number(chunkMatch[1]);
      chunkAttempts.set(index, (chunkAttempts.get(index) || 0) + 1);
      if (index === 1 && chunkAttempts.get(index) === 1) throw new TypeError("network offline");
      return {chunk_index: index};
    }
    if (path === "/v1/uploads/upload-1/complete") return {id: "page-1"};
    throw new Error(`unexpected request: ${path}`);
  };

  const options = {
    file,
    title: "弱网测试",
    mode: "document",
    request,
    storage,
    randomUUID: () => "same-idempotency-key",
    hashBlob,
    onProgress: (uploaded, total) => progress.push([uploaded, total]),
  };

  await assert.rejects(uploadResumable(options), /network offline/);
  assert.notEqual(storage.getItem(storageKey), null);
  assert.deepEqual([...chunkAttempts], [[0, 1], [1, 1]]);

  assert.deepEqual(await uploadResumable(options), {id: "page-1"});
  assert.equal(storage.getItem(storageKey), null);
  assert.equal(projectCreates, 1);
  assert.equal(uploadCreates, 2);
  assert.equal(uploadBodies[0].idempotency_key, uploadBodies[1].idempotency_key);
  assert.equal(chunkAttempts.get(0), 1, "已确认的第 0 片不得重传");
  assert.equal(chunkAttempts.get(1), 2);
  assert.equal(chunkAttempts.get(2), 1);
  assert.deepEqual(progress, [[0, 10], [4, 10], [4, 10], [8, 10], [10, 10]]);
});

test("过期会话更换幂等键但保留原项目", async () => {
  const storage = new MemoryStorage();
  const file = fakeFile("abcd");
  const keys = ["first-key", "second-key"];
  const uploadBodies = [];
  let projectCreates = 0;

  const request = async (path, options) => {
    if (path === "/v1/projects") {
      projectCreates += 1;
      return {id: "project-1"};
    }
    if (path === "/v1/uploads") {
      uploadBodies.push(JSON.parse(options.body));
      if (uploadBodies.length === 1) return {status: "expired"};
      return {id: "upload-2", status: "pending", chunk_size: 4, total_chunks: 1, received_chunks: []};
    }
    if (path.endsWith("/chunks/0")) return {chunk_index: 0};
    if (path.endsWith("/complete")) return {id: "page-2"};
    throw new Error(`unexpected request: ${path}`);
  };

  await uploadResumable({
    file,
    title: "过期恢复",
    mode: "document",
    request,
    storage,
    randomUUID: () => keys.shift(),
    hashBlob,
  });

  assert.equal(projectCreates, 1);
  assert.equal(uploadBodies[0].project_id, "project-1");
  assert.equal(uploadBodies[1].project_id, "project-1");
  assert.notEqual(uploadBodies[0].idempotency_key, uploadBodies[1].idempotency_key);
});

test("未知 MIME 可按扩展名安全回退", () => {
  assert.equal(fileMimeType(fakeFile("x", "page.JPEG", "")), "image/jpeg");
  assert.equal(fileMimeType(fakeFile("x", "page.heic", "application/octet-stream")), "image/heic");
});
