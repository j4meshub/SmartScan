import {expect, test} from "@playwright/test";

test("H5 可从 /smartscan/ 子路径加载并保留 Hash 路由", async ({page}) => {
  await page.goto("/smartscan/#home");

  await expect(page).toHaveURL(/\/smartscan\/#home$/);
  await expect(page.locator(".brand")).toContainText("SmartScan");
  await expect(page.locator("script[src='app.js']")).toHaveCount(1);
});

test("HTTP IP缺少randomUUID和SubtleCrypto时仍完成上传加密准备", async ({page}) => {
  await page.goto("/smartscan/");
  const result = await page.evaluate(async () => {
    const {uploadResumable} = await import("./resumable-upload.js");
    const paths = [];
    const cryptoImpl = {
      getRandomValues(bytes) {
        bytes.fill(0x5a);
        return bytes;
      },
    };
    const request = async (path, options) => {
      paths.push(path);
      if (path === "/v1/projects") return {id: "project-browser"};
      if (path === "/v1/uploads") {
        const body = JSON.parse(options.body);
        return {
          id: "upload-browser",
          status: "pending",
          chunk_size: body.size_bytes,
          total_chunks: 1,
          received_chunks: [],
        };
      }
      if (path.endsWith("/chunks/0")) return {chunk_index: 0};
      if (path.endsWith("/complete")) return {id: "page-browser"};
      throw new Error(`unexpected request: ${path}`);
    };
    const pageResult = await uploadResumable({
      file: new File(["http-ip-browser"], "page.png", {type: "image/png", lastModified: 1}),
      title: "HTTP IP兼容",
      mode: "document",
      request,
      storage: localStorage,
      cryptoImpl,
    });
    return {pageResult, paths};
  });
  expect(result).toEqual({
    pageResult: {id: "page-browser"},
    paths: [
      "/v1/projects",
      "/v1/uploads",
      "/v1/uploads/upload-browser/chunks/0",
      "/v1/uploads/upload-browser/complete",
    ],
  });
});
