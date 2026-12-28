import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { apiClient, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../context/ToastContext";

const schema = z.object({
  token: z.string().min(10, "Reset token is required"),
  new_password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .regex(/[A-Z]/, "Must include uppercase")
    .regex(/[a-z]/, "Must include lowercase")
    .regex(/[0-9]/, "Must include digit"),
});

type Values = z.infer<typeof schema>;

export const ResetPasswordPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { token: searchParams.get("token") || "" },
  });

  const onSubmit = async (values: Values) => {
    setError(null);
    try {
      await apiClient.post("/auth/reset-password", values);
      showToast("Password reset successfully", "success");
      navigate("/login");
    } catch (err) {
      setError(getApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4">
      <div className="card w-full max-w-md p-8">
        <h1 className="text-xl font-bold text-slate-900">Set New Password</h1>
        {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>}
        <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4">
          <div>
            <label htmlFor="rp_token" className="block text-sm font-medium text-slate-700 mb-1">
              Reset Token
            </label>
            <input id="rp_token" className="input-field" {...register("token")} />
            {errors.token && <p className="mt-1 text-xs text-red-600">{errors.token.message}</p>}
          </div>
          <div>
            <label htmlFor="rp_password" className="block text-sm font-medium text-slate-700 mb-1">
              New Password
            </label>
            <input id="rp_password" type="password" className="input-field" {...register("new_password")} />
            {errors.new_password && <p className="mt-1 text-xs text-red-600">{errors.new_password.message}</p>}
          </div>
          <button type="submit" disabled={isSubmitting} className="btn-primary w-full">
            {isSubmitting ? "Updating..." : "Reset Password"}
          </button>
        </form>
        <div className="mt-5 text-center">
          <Link to="/login" className="text-sm text-blue-600 hover:underline">
            Back to Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};
