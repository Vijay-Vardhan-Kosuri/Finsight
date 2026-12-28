import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link } from "react-router-dom";
import { apiClient, getApiErrorMessage } from "../../api/client";

const schema = z.object({
  email: z.string().email("Please enter a valid email address"),
});

export const ForgotPasswordPage: React.FC = () => {
  const [issuedToken, setIssuedToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<{ email: string }>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: { email: string }) => {
    setError(null);
    try {
      const res = await apiClient.post("/auth/forgot-password", values);
      setIssuedToken(res.data.reset_token || "sent");
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4">
      <div className="card w-full max-w-md p-8">
        <h1 className="text-xl font-bold text-slate-900">Reset your password</h1>
        <p className="mt-1 text-sm text-slate-500">Enter your email to request a password reset token.</p>

        {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}

        {issuedToken ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-lg bg-blue-50 border border-blue-200 p-4 text-sm text-blue-900">
              <p className="font-medium">Reset instructions issued.</p>
              {issuedToken !== "sent" && (
                <p className="mt-1 text-xs break-all">
                  Token: <code className="font-mono">{issuedToken}</code>
                </p>
              )}
            </div>
            <Link
              to={issuedToken !== "sent" ? `/reset-password?token=${encodeURIComponent(issuedToken)}` : "/reset-password"}
              className="btn-primary w-full text-center"
            >
              Proceed to Reset Password
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4" noValidate>
            <div>
              <label htmlFor="fp_email" className="block text-sm font-medium text-slate-700 mb-1">
                Email address
              </label>
              <input id="fp_email" type="email" className="input-field" {...register("email")} />
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </div>
            <button type="submit" disabled={isSubmitting} className="btn-primary w-full">
              {isSubmitting ? "Submitting..." : "Send Reset Token"}
            </button>
          </form>
        )}

        <div className="mt-6 text-center">
          <Link to="/login" className="text-sm font-medium text-blue-600 hover:underline">
            Back to Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};
