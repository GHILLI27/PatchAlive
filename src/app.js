import { createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";

const BRANDS = {
  google: ["Google", "support.google.com"],
  apple: ["Apple", "support.apple.com, www.apple.com"],
  samsung: ["Samsung", "security.samsungmobile.com, www.samsung.com"],
  microsoft: ["Microsoft", "support.microsoft.com, learn.microsoft.com"],
  netgear: ["Netgear", "www.netgear.com, kb.netgear.com"],
  "tp-link": ["TP-Link", "www.tp-link.com"],
  asus: ["ASUS", "www.asus.com"],
  lenovo: ["Lenovo", "support.lenovo.com, pcsupport.lenovo.com"],
  dell: ["Dell", "www.dell.com"],
  hp: ["HP", "support.hp.com"],
  "d-link": ["D-Link", "support.dlink.com, www.dlink.com, supportannouncement.us.dlink.com"],
};
const SAMPLE_URL = "https://support.google.com/pixelphone/answer/4457705?hl=en";
const LABEL = { SUPPORTED: "SUPPORTED PER PAGE", ENDED: "UPDATES ENDED", UNKNOWN: "NOT PROVEN" };

const $ = (id) => document.getElementById(id);
const address = (window.PATCHALIVE_CONTRACT || "").trim();
const reader = createClient({ chain: studionet });
let wallet = null; // { provider, account }
const found = [];

const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

function fail(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

async function read(functionName, args = []) {
  return await reader.readContract({ address, functionName, args });
}

// ---- wallet -------------------------------------------------------------
window.addEventListener("eip6963:announceProvider", (event) => {
  if (!found.some((w) => w.info.uuid === event.detail.info.uuid)) found.push(event.detail);
});
window.dispatchEvent(new Event("eip6963:requestProvider"));

let walletError = null;

async function useWallet(raw) {
  // Keep the wallet's own message (for example "rejected") for the user.
  const provider = {
    request: async (args) => {
      try { return await raw.request(args); }
      catch (error) { walletError = error; throw error; }
    },
  };
  const [account] = await provider.request({ method: "eth_requestAccounts" });
  const chainId = "0x" + studionet.id.toString(16);
  if ((await provider.request({ method: "eth_chainId" })) !== chainId) {
    try {
      await provider.request({ method: "wallet_switchEthereumChain", params: [{ chainId }] });
    } catch {
      await provider.request({
        method: "wallet_addEthereumChain",
        params: [{ chainId, chainName: studionet.name, rpcUrls: studionet.rpcUrls.default.http, nativeCurrency: studionet.nativeCurrency }],
      });
      await provider.request({ method: "wallet_switchEthereumChain", params: [{ chainId }] });
    }
  }
  wallet = { provider, account };
  $("connect").textContent = account.slice(0, 6) + "..." + account.slice(-4);
}

function pickWallet() {
  return new Promise((resolve, reject) => {
    const list = found.length ? found : window.ethereum ? [{ info: { name: "Browser wallet" }, provider: window.ethereum }] : [];
    if (!list.length) return reject(new Error("No wallet found. Install MetaMask or Rabby."));
    const dialog = $("wallets");
    let chosen = false;
    $("walletList").replaceChildren(...list.map((item) => {
      const button = el("button", item.info.name);
      button.onclick = () => {
        chosen = true;
        dialog.close();
        useWallet(item.provider).then(resolve, reject);
      };
      return button;
    }));
    dialog.onclose = () => { if (!chosen) reject(new Error("Wallet connection cancelled.")); };
    dialog.showModal();
  });
}

// ---- display ------------------------------------------------------------
function show(record) {
  const box = el("div", undefined, "sticker " + record.status);
  box.append(el("span", LABEL[record.status], "stamp"));
  box.append(el("h3", record.brand + " " + record.model));
  if (record.end_date) box.append(el("p", "Support end date on the page: " + record.end_date));
  if (record.quote) box.append(el("blockquote", record.quote));
  if (record.status === "SUPPORTED" && !record.end_date) {
    box.append(el("p", "The page gives no exact end date. If it promises a number of years, count from your model's launch date."));
  }
  if (record.status === "UNKNOWN") {
    box.append(el("p", record.listed ? "The page mentions this model but does not clearly state its update status." : "This model name was not found on that page."));
  }
  const link = el("a", "Open the source page");
  link.href = record.url.startsWith("https://") ? record.url : "#";
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  const share = el("a", "Link to this result");
  share.href = "?id=" + Number(record.id);
  const p = el("p");
  p.append(link, " · ", share);
  box.append(p, el("p", "Check #" + record.id + " on " + record.checked_at, "hint"));
  $("result").replaceChildren(box);
  $("result").hidden = false;
}

async function loadRecent() {
  const list = JSON.parse(await read("get_recent"));
  if (!list.length) {
    $("recent").replaceChildren(el("li", "No checks yet. Be the first.", "hint"));
    return;
  }
  $("recent").replaceChildren(...list.map((record) => {
    const item = el("li", undefined, record.status);
    const button = el("button");
    button.append(el("span", record.brand + " " + record.model), el("b", LABEL[record.status]));
    button.onclick = () => { show(record); $("result").scrollIntoView({ behavior: "smooth" }); };
    item.append(button);
    return item;
  }));
}

// ---- check --------------------------------------------------------------
let ticking;
function timer(on) {
  clearInterval(ticking);
  $("wait").hidden = !on;
  if (!on) return;
  const start = Date.now();
  const draw = () => {
    const s = Math.floor((Date.now() - start) / 1000);
    $("secs").textContent = s + "s";
    $("arc").style.strokeDashoffset = 326.7 * (1 - Math.min(s / 120, 1));
  };
  draw();
  ticking = setInterval(draw, 1000);
}

async function fees(client, request) {
  try {
    return await client.estimateTransactionFeesForWrite(request);
  } catch {
    try { return await client.estimateTransactionFees(); } catch { return undefined; }
  }
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  fail("");
  walletError = null;
  $("result").hidden = true;
  const brand = $("brand").value;
  const model = $("model").value.trim();
  const url = $("url").value.trim();
  $("go").disabled = true;
  try {
    if (!address) throw new Error("Contract address is not set in config.js.");
    if (!wallet) await pickWallet();
    timer(true);
    $("phase").textContent = "Approve the transaction in your wallet.";
    const mine = wallet.account.toLowerCase();
    const totalBefore = Number(await read("get_total"));
    const client = createClient({ chain: studionet, account: wallet.account, provider: wallet.provider });
    const request = { address, functionName: "check_device", args: [brand, model, url], value: 0n };
    const estimate = await fees(client, request);
    if (estimate) request.fees = { distribution: estimate.distribution, messageAllocations: estimate.messageAllocations, feeValue: estimate.feeValue };
    const hash = await client.writeContract(request);
    $("phase").textContent = "Validators are reading the support page. This can take a few minutes.";
    await reader.waitForTransactionReceipt({ hash, status: "ACCEPTED", interval: 5000, retries: 120 });
    // Only this wallet's own check of this model and this page counts, and only
    // if it was saved after we sent ours. Another person's check of the same
    // model can never be shown here.
    const raw = await read("find_mine", [mine, brand, model, url]);
    const record = raw ? JSON.parse(raw) : null;
    const own = record
      && Number(record.id) >= totalBefore
      && String(record.requester).toLowerCase() === mine
      && record.brand === BRANDS[brand][0];
    if (!own) {
      throw new Error("Nothing was saved. The page could not be read, the validators disagreed, or the link was rejected. Check the link and try again.");
    }
    show(record);
    await loadRecent();
  } catch (error) {
    fail(String(walletError?.message || error?.shortMessage || error?.message || error));
  } finally {
    timer(false);
    $("go").disabled = false;
  }
});

// ---- start --------------------------------------------------------------
for (const [key, [name]] of Object.entries(BRANDS)) $("brand").append(new Option(name, key));
const hosts = () => ($("hosts").textContent = "Accepted hosts: " + BRANDS[$("brand").value][1] + ". On www sites (except Apple) use a support or end-of-service page.");
$("brand").onchange = hosts;
hosts();
for (const chip of document.querySelectorAll(".chip")) {
  chip.onclick = () => {
    $("brand").value = "google";
    hosts();
    $("model").value = chip.dataset.model;
    $("url").value = SAMPLE_URL;
  };
}
$("connect").onclick = () => pickWallet().then(() => fail(""), (e) => fail(e.message));

if (address) {
  $("contract").textContent = "GenLayer Studio contract: " + address;
  const id = new URLSearchParams(location.search).get("id");
  if (id !== null && /^\d{1,9}$/.test(id)) {
    read("get_check", [Number(id)]).then((raw) => raw && show(JSON.parse(raw))).catch(() => fail("Could not load that result."));
  }
  loadRecent().catch(() => fail("Could not read the contract. Check the address in config.js."));
} else {
  fail("Contract address is not set in config.js.");
}
