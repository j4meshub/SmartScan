import assert from "node:assert/strict";
import test from "node:test";

import {
  aiCandidateSummary,
  canDecideEnhancement,
  confidencePercent,
  createAiIdempotencyKey,
  hasPageSuggestion,
  latestEnhancement,
  queuedSuggestionJob,
  shouldPollEnhancements,
  sourceVersionPreview,
} from "../ai-enhancements.js";

test("重提保护和排队取消限定当前项目、页面、版本与建议类型", () => {
  const page={id:"page1",active_result_version:1};
  const accepted={page_id:"page1",project_id:"project1",source_result_version:1,enhancement_kind:"recommended",status:"accepted"};
  const queued={...accepted,status:"queued",processing_job_id:"job-2"};
  const canceled={...queued,status:"canceled"};
  assert.equal(hasPageSuggestion([queued,accepted],page,"recommended"),true);
  assert.equal(hasPageSuggestion([accepted],page,"complex_ocr"),false);
  assert.equal(hasPageSuggestion([accepted],{...page,active_result_version:2},"recommended"),false);
  assert.equal(hasPageSuggestion([accepted],{...page,id:"page2"},"recommended"),false);
  assert.equal(latestEnhancement([canceled,accepted],1,"recommended"),accepted);
  assert.equal(latestEnhancement([queued,accepted],1,"recommended"),queued);
  assert.equal(queuedSuggestionJob(queued,page,"project1"),"job-2");
  for(const invalid of [{project_id:"other"},{page_id:"other"},{status:"processing"},{status:"accepted"},{source_result_version:2},{processing_job_id:null},{processing_job_id:"../job-1"}]){
    assert.equal(queuedSuggestionJob({...queued,...invalid},page,"project1"),null);
  }
});

test("AI 幂等键使用安全随机数且符合接口格式", () => {
  const key = createAiIdempotencyKey("page/一", 3, {randomUUID:() => "12345678-1234-4234-8234-123456789abc"});
  assert.match(key, /^[A-Za-z0-9_.:-]{16,100}$/);
  assert.match(key, /\.v3\./);
  assert.throws(() => createAiIdempotencyKey("p", 0, {}), /ai_source_version_invalid/);
});

test("HTTP 环境下 AI 请求使用安全随机字节，缺少安全随机源时拒绝提交", () => {
  const cryptoApi = {
    getRandomValues(bytes) {
      assert.equal(this, cryptoApi);
      return bytes.fill(0xff);
    },
  };
  assert.equal(createAiIdempotencyKey("page/一", 3, cryptoApi),
    "h5-ai.page__.v3.ffffffff-ffff-4fff-bfff-ffffffffffff");
  assert.throws(() => createAiIdempotencyKey("page", 1, {}), /secure_random_unavailable/);
});

test("AI 候选仅提取面向用户的业务建议，不暴露 Provider 字段", () => {
  const enhancement = {
    provider_id:"internal-provider",
    model:"secret-model",
    candidate_result:{tasks:{
      classify_page:{label:"document",confidence:.91},
      detect_orientation:{rotation_degrees:90,confidence:.88},
      extract_title:{candidates:[{text:"次选",confidence:.6},{text:"会议纪要",confidence:.96}]},
      extract_page_number:{status:"detected",raw_label:"IV",normalized_number:4,confidence:.82},
    }},
  };
  assert.deepEqual(aiCandidateSummary(enhancement), [
    {kind:"classification",value:"document",confidence:.91},
    {kind:"orientation",value:90,confidence:.88},
    {kind:"title",value:"会议纪要",confidence:.96},
    {kind:"pageNumber",value:"IV",confidence:.82},
  ]);
  assert.doesNotMatch(JSON.stringify(aiCandidateSummary(enhancement)), /provider|secret-model/);
});

test("复杂 OCR 候选展示公式、表格和版面文字且保持结构化顺序", () => {
  const enhancement={candidate_result:{tasks:{ocr_formula:{blocks:[
    {block_type:"formula",latex_candidate:"x^2+y^2=z^2",confidence:.96},
    {block_type:"table",confidence:.9,cells:[
      {row:1,column:1,text_candidate:"98"},{row:0,column:1,text_candidate:"成绩"},
      {row:1,column:0,text_candidate:"数学"},{row:0,column:0,text_candidate:"科目"},
    ]},
    {block_type:"layout",role:"paragraph",text_candidate:"复杂版面正文",confidence:.89},
  ]}}}};
  assert.deepEqual(aiCandidateSummary(enhancement),[
    {kind:"formula",value:"x^2+y^2=z^2",confidence:.96},
    {kind:"table",value:"科目 | 成绩 / 数学 | 98",confidence:.9},
    {kind:"layout",value:"复杂版面正文",confidence:.89},
  ]);
});

test("AI 状态选择、轮询、决定和基础版本预览遵守源版本", () => {
  const old={id:"old",status:"accepted",source_result_version:1};
  const current={id:"current",status:"processing",source_result_version:2};
  const recommended={...current,enhancement_kind:"recommended"};
  assert.equal(latestEnhancement([old,current],2), current);
  assert.equal(latestEnhancement([{...old,enhancement_kind:"complex_ocr"},recommended],1,"recommended"),recommended);
  assert.equal(shouldPollEnhancements([old,current]), true);
  assert.equal(canDecideEnhancement({...current,status:"candidate_ready"},2), true);
  assert.equal(canDecideEnhancement({...current,status:"candidate_ready"},3), false);
  assert.equal(sourceVersionPreview(old,{active_result_version:2}),1);
  assert.equal(sourceVersionPreview(old,{active_result_version:1}),null);
  assert.equal(confidencePercent(.876),88);
});
