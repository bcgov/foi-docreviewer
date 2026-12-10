import { fetchDocumentAnnotations } from "./docReviewerService";
import { httpGETBigRequest } from "../httpRequestHandler";

jest.mock("../httpRequestHandler", () => ({
  httpGETRequest: jest.fn(),
  httpGETBigRequest: jest.fn(),
  httpPOSTRequest: jest.fn(),
  httpGETRequestSOLR: jest.fn(),
}));

jest.mock("../../services/UserService", () => ({
  __esModule: true,
  default: {
    getToken: jest.fn(() => "token-123"),
  },
  getToken: jest.fn(() => "token-123"),
}));

jest.mock("../../services/StoreService", () => ({
  store: {
    dispatch: jest.fn(),
  },
}));

jest.mock("../../helper/helper", () => ({
  errorToast: jest.fn(),
}));

jest.mock("../endpoints", () => ({
  __esModule: true,
  default: {
    DOCREVIEWER_ANNOTATION: "http://docreviewer/api/annotation",
    DOCREVIEWER_REDACTION: "http://docreviewer/api/redaction",
  },
}));

const mockedHttpGETBigRequest = httpGETBigRequest as jest.MockedFunction<typeof httpGETBigRequest>;

describe("fetchDocumentAnnotations", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    const userServiceModule = require("../../services/UserService");
    userServiceModule.default.getToken.mockReturnValue("token-123");
    userServiceModule.getToken.mockReturnValue("token-123");
  });

  it("passes the configured timeout to httpGETBigRequest", async () => {
    mockedHttpGETBigRequest.mockResolvedValueOnce({ data: { 42: ["<redact />"] } } as any);
    const callback = jest.fn();
    const errorCallback = jest.fn();

    fetchDocumentAnnotations(51081, "redline", 42, callback, errorCallback, 900000);
    await Promise.resolve();
    await Promise.resolve();

    expect(mockedHttpGETBigRequest).toHaveBeenCalledWith(
      "http://docreviewer/api/annotation/51081/redline/document/42",
      {},
      "token-123",
      900000
    );
    expect(callback).toHaveBeenCalledWith({ 42: ["<redact />"] });
    expect(errorCallback).not.toHaveBeenCalled();
  });

  it("calls errorCallback with structured details when the annotation request fails", async () => {
    const requestError = {
      response: {
        status: 504,
        data: { message: "Gateway Timeout" },
      },
    };
    mockedHttpGETBigRequest.mockRejectedValueOnce(requestError);
    const callback = jest.fn();
    const errorCallback = jest.fn();

    fetchDocumentAnnotations(51081, "redline", 42, callback, errorCallback, 900000);
    await Promise.resolve();
    await Promise.resolve();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalledWith({
      message: "Error in fetching annotations for a document",
      url: "http://docreviewer/api/annotation/51081/redline/document/42",
      status: 504,
      response: { message: "Gateway Timeout" },
      error: requestError,
    });
  });
});

describe("saveAnnotation", () => {
  const { saveAnnotation } = require("./docReviewerService");
  const { httpPOSTRequest } = require("../httpRequestHandler");
  const { errorToast } = require("../../helper/helper");
  const flush = async () => {
    for (let i = 0; i < 5; i++) await Promise.resolve();
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("calls back on a saved annotation", async () => {
    httpPOSTRequest.mockResolvedValueOnce({ data: { status: true, annotationid: "a,b" } });
    const callback = jest.fn();
    const errorCallback = jest.fn();

    saveAnnotation("51081", "<xfdf />", callback, errorCallback, 1);
    await flush();

    expect(callback).toHaveBeenCalledWith({ status: true, annotationid: "a,b" });
    expect(errorCallback).not.toHaveBeenCalled();
    expect(errorToast).not.toHaveBeenCalled();
  });

  it("treats a response with status false as an error and tells the user", async () => {
    httpPOSTRequest.mockResolvedValueOnce({ data: { status: false, message: "Failed to save Annotation" } });
    const callback = jest.fn();
    const errorCallback = jest.fn();

    saveAnnotation("51081", "<xfdf />", callback, errorCallback, 1);
    await flush();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalled();
    expect(errorToast).toHaveBeenCalledTimes(1);
  });

  it("tells the user when the save request fails", async () => {
    httpPOSTRequest.mockRejectedValueOnce(new Error("Request failed with status code 500"));
    const callback = jest.fn();
    const errorCallback = jest.fn();

    saveAnnotation("51081", "<xfdf />", callback, errorCallback, 1);
    await flush();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalled();
    expect(errorToast).toHaveBeenCalledTimes(1);
  });
});

describe("error toasts", () => {
  const { saveAnnotation, deleteAnnotation, deleteRedaction } = require("./docReviewerService");
  const { httpPOSTRequest } = require("../httpRequestHandler");
  const { errorToast } = require("../../helper/helper");
  const flush = async () => {
    for (let i = 0; i < 5; i++) await Promise.resolve();
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("shows one toast, with a fixed id, when a save answers without a body", async () => {
    httpPOSTRequest.mockResolvedValueOnce({ data: "" });
    const errorCallback = jest.fn();

    saveAnnotation("51081", "<xfdf />", jest.fn(), errorCallback, 1);
    await flush();

    expect(errorCallback).toHaveBeenCalledTimes(1);
    expect(errorToast).toHaveBeenCalledTimes(1);
    expect(errorToast).toHaveBeenCalledWith(expect.any(String), "annotation-save-error");
  });

  it.each([
    ["deleteAnnotation", deleteAnnotation],
    ["deleteRedaction", deleteRedaction],
  ])("%s treats status false as an error and shows one toast", async (_name, remove) => {
    httpPOSTRequest.mockResolvedValueOnce({ data: { status: false, message: "Failed to deactivate Annotation" } });
    const callback = jest.fn();
    const errorCallback = jest.fn();

    remove("51081", 1, [{ annotationname: "a" }], callback, errorCallback);
    await flush();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalledTimes(1);
    expect(errorToast).toHaveBeenCalledTimes(1);
  });
});

describe("fetchAnnotationsByPagination", () => {
  const { fetchAnnotationsByPagination } = require("./docReviewerService");
  const pageUrl = "http://docreviewer/api/annotation/51081/redline/2/500";
  const flush = async () => {
    for (let i = 0; i < 5; i++) await Promise.resolve();
  };

  beforeEach(() => {
    jest.clearAllMocks();
    const userServiceModule = require("../../services/UserService");
    userServiceModule.default.getToken.mockReturnValue("token-123");
  });

  it("requests the page for the layer and passes the data to the callback", async () => {
    const page = { data: { 42: ["<redact />"] }, meta: { has_next: false } };
    mockedHttpGETBigRequest.mockResolvedValueOnce({ data: page } as any);
    const callback = jest.fn();
    const errorCallback = jest.fn();

    fetchAnnotationsByPagination(51081, 2, 500, callback, errorCallback, "redline");
    await flush();

    expect(mockedHttpGETBigRequest).toHaveBeenCalledWith(pageUrl, {}, "token-123");
    expect(callback).toHaveBeenCalledWith(page);
    expect(errorCallback).not.toHaveBeenCalled();
  });

  it("calls errorCallback with structured details when the page request fails", async () => {
    const requestError = { response: { status: 500, data: { message: "boom" } } };
    mockedHttpGETBigRequest.mockRejectedValueOnce(requestError);
    const callback = jest.fn();
    const errorCallback = jest.fn();

    fetchAnnotationsByPagination(51081, 2, 500, callback, errorCallback, "redline");
    await flush();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalledWith({
      message: "Error in fetching annotations for a document",
      url: pageUrl,
      status: 500,
      response: { message: "boom" },
      error: requestError,
    });
  });

  it("treats a response without data as an error", async () => {
    mockedHttpGETBigRequest.mockResolvedValueOnce({ data: undefined } as any);
    const callback = jest.fn();
    const errorCallback = jest.fn();

    fetchAnnotationsByPagination(51081, 2, 500, callback, errorCallback, "redline");
    await flush();

    expect(callback).not.toHaveBeenCalled();
    expect(errorCallback).toHaveBeenCalledWith(expect.objectContaining({ url: pageUrl, status: undefined }));
  });
});
