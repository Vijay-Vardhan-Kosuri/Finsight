import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient, getApiErrorMessage } from "../../api/client";

export const VerifyEmailPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [status, setStatus] = useState<"idle" | "success" | "error">("idle");
  const [message, setMessage] = useState("");

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post("/auth/verify-email", { token });
      setStatus("success");
      setMessage("Your email address has been verified.");
    } catch (err) {
      setStatus("error");
      setMessage(getApiErrorMessage(err, "Verification failed"));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4">
      <div className="card w-full max-w-md p-8">
        <h1 className="text-xl font-bold text-slate-900">Verify Email Address</h1>
        <form onSubmit={handleVerify} className="mt-4 space-y-4">
          <div>
            <label htmlFor="ve_token" className="block text-sm font-medium text-slate-700 mb-1">
              Verification Token
            </label>
            <input
              id="ve_token"
              className="input-field"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn-primary w-full">
            Verify Email
          </button>
        </form>
        {status !== "idle" && (
          <div
            className={`mt-4 rounded-lg p-3 text-sm ${
              status === "success" ? "bg-emerald-50 text-emerald-800" : "bg-red-50 text-red-700"
            }`}
          >
            {message}
          </div>
        )}
        <div className="mt-5 text-center">
          <Link to="/login" className="text-sm text-blue-600 hover:underline">
            Go to Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};
