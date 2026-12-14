import {secureRandomUuid} from "./secure-random.js";

const RUNNING_STATUSES = new Set(["queued", "processing"]);
const candidatePreview = value => String(value || "").trim().slice(0, 512);

export function createAiIdempotencyKey(pageId, sourceVersion, cryptoApi = globalThis.crypto) {
  if (!Number.isInteger(sourceVersion) || sourceVersion < 1) throw new Error("ai_source_version_invalid");
  const safePage = String(pageId || "page").replace(/[^A-Za-z0-9_.:-]/g, "_").slice(0, 24);
  return `h5-ai.${safePage}.v${sourceVersion}.${secureRandomUuid(cryptoApi)}`.slice(0, 100);
}

export function latestEnhancement(enhancements, sourceVersion, enhancementKind = null) {
  const items = Array.isArray(enhancements) ? enhancements : [];
  const matchingKind = enhancementKind ? items.filter(item => item.enhancement_kind === enhancementKind) : items;
  const current = matchingKind.filter(item => item.source_result_version === sourceVersion);
  const latest = current[0] || matchingKind[0] || null;
  // 取消误点产生的任务后，恢复同版、同类型的建议。
  if (latest?.status === "canceled") {
    return current.find(item => item.status !== "canceled") || latest;
  }
  return latest;
}

export function hasPageSuggestion(enhancements, page, kind) {
  return enhancements.some(item => item.page_id === page?.id &&
    item.source_result_version === page?.active_result_version &&
    item.enhancement_kind === kind && ["candidate_ready", "accepted"].includes(item.status));
}

export function queuedSuggestionJob(enhancement, page, projectId) {
  const jobId = enhancement?.processing_job_id;
  if (!page || !projectId || enhancement?.status !== "queued" ||
      enhancement.page_id !== page.id || enhancement.project_id !== projectId ||
      enhancement.source_result_version !== page.active_result_version ||
      typeof jobId !== "string" || !/^[a-zA-Z0-9_-]{1,64}$/.test(jobId)) return null;
  return jobId;
}

export function shouldPollEnhancements(enhancements) {
  return (Array.isArray(enhancements) ? enhancements : []).some(item => RUNNING_STATUSES.has(item.status));
}

export function aiCandidateSummary(enhancement) {
  const tasks = enhancement?.candidate_result?.tasks;
  if (!tasks || typeof tasks !== "object" || Array.isArray(tasks)) return [];
  const rows = [];
  const classification = tasks.classify_page;
  if (classification?.label) rows.push({kind:"classification", value:String(classification.label), confidence:classification.confidence});
  const orientation = tasks.detect_orientation;
  if ([0, 90, 180, 270].includes(orientation?.rotation_degrees)) rows.push({kind:"orientation", value:Number(orientation.rotation_degrees), confidence:orientation.confidence});
  const title = Array.isArray(tasks.extract_title?.candidates)
    ? [...tasks.extract_title.candidates].filter(item => typeof item?.text === "string" && item.text.trim()).sort((a,b) => Number(b.confidence || 0) - Number(a.confidence || 0))[0]
    : null;
  if (title) rows.push({kind:"title", value:title.text.trim(), confidence:title.confidence});
  const pageNumber = tasks.extract_page_number;
  if (pageNumber?.status === "detected" && (pageNumber.raw_label || Number.isInteger(pageNumber.normalized_number))) {
    rows.push({kind:"pageNumber", value:String(pageNumber.raw_label || pageNumber.normalized_number), confidence:pageNumber.confidence});
  }
  const complexOcr = tasks.ocr_formula;
  const blocks = Array.isArray(complexOcr?.blocks) ? complexOcr.blocks.slice(0, 40) : [];
  for (const block of blocks) {
    if (block?.block_type === "formula" && typeof block.latex_candidate === "string" && block.latex_candidate.trim()) {
      rows.push({kind:"formula", value:candidatePreview(block.latex_candidate), confidence:block.confidence});
      continue;
    }
    if (block?.block_type === "table" && Array.isArray(block.cells)) {
      const cells = block.cells.slice(0, 200)
        .filter(cell => Number.isInteger(cell?.row) && Number.isInteger(cell?.column) && typeof cell?.text_candidate === "string")
        .sort((left,right) => left.row-right.row || left.column-right.column);
      const rowValues = new Map();
      for (const cell of cells) {
        const value=cell.text_candidate.trim();
        if (!value) continue;
        if (!rowValues.has(cell.row)) rowValues.set(cell.row, []);
        rowValues.get(cell.row).push(value);
      }
      const value=candidatePreview([...rowValues.values()].map(row => row.join(" | ")).join(" / "));
      if (value) rows.push({kind:"table", value, confidence:block.confidence});
      continue;
    }
    if (block?.block_type === "layout" && typeof block.text_candidate === "string" && block.text_candidate.trim()) {
      rows.push({kind:"layout", value:candidatePreview(block.text_candidate), confidence:block.confidence});
    }
  }
  return rows;
}

export function confidencePercent(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  return Math.round(Math.max(0, Math.min(1, number)) * 100);
}

export function canDecideEnhancement(enhancement, activeVersion) {
  return enhancement?.status === "candidate_ready" && enhancement.source_result_version === activeVersion;
}

export function sourceVersionPreview(enhancement, page) {
  if (!enhancement || enhancement.status !== "accepted") return null;
  if (!Number.isInteger(enhancement.source_result_version) || enhancement.source_result_version < 1) return null;
  if (!page || page.active_result_version === enhancement.source_result_version) return null;
  return enhancement.source_result_version;
}
