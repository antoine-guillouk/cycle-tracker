// Keeps the decryption key in IndexedDB between visits. The key is a non-extractable CryptoKey:
// it can decrypt but its bytes can never be read back, by this code or by anything injected into
// the page. Thin browser adapter, not unit tested (no IndexedDB in Node).

const DATABASE = "cycle-tracker";
const STORE = "keys";
const ENTRY = "data-key";

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(new Error("key store unavailable"));
  });
}

async function run<T>(mode: IDBTransactionMode, action: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const database = await open();
  try {
    return await new Promise<T>((resolve, reject) => {
      const transaction = database.transaction(STORE, mode);
      const request = action(transaction.objectStore(STORE));
      transaction.oncomplete = () => resolve(request.result);
      transaction.onerror = () => reject(new Error("key store unavailable"));
    });
  } finally {
    database.close();
  }
}

export async function loadKey(): Promise<CryptoKey | null> {
  return ((await run("readonly", (store) => store.get(ENTRY))) as CryptoKey | undefined) ?? null;
}

export async function saveKey(key: CryptoKey): Promise<void> {
  await run("readwrite", (store) => store.put(key, ENTRY));
}

export async function forgetKey(): Promise<void> {
  await run("readwrite", (store) => store.delete(ENTRY));
}
