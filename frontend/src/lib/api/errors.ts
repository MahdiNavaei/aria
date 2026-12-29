export class ApiError extends Error {
  public readonly status: number;
  public readonly body: string;
  public readonly retryable: boolean;

  constructor(status: number, body: string) {
    super(`API Error ${status}: ${body}`);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
    this.retryable = status >= 500 || status === 429;
  }

  get isNotFound() {
    return this.status === 404;
  }

  get isUnauthorized() {
    return this.status === 401;
  }

  get isRateLimited() {
    return this.status === 429;
  }

  get isServerError() {
    return this.status >= 500;
  }

  toUserMessage(): string {
    if (this.isNotFound) return "Resource not found.";
    if (this.isUnauthorized) return "Authentication required.";
    if (this.isRateLimited) return "Too many requests. Please wait.";
    if (this.isServerError) return "Server error. Please try again later.";
    return "Something went wrong.";
  }
}
