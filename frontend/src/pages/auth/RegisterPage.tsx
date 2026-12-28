import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { apiClient, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../context/ToastContext";

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters"),
  email: z.string().email("Please enter a valid email address"),
  password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .regex(/[A-Z]/, "Must include an uppercase letter")
    .regex(/[a-z]/, "Must include a lowercase letter")
    .regex(/[0-9]/, "Must include a digit"),
  preferred_currency: z.string().length(3),
});

type RegisterValues = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [verificationToken, setVerificationToken] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { preferred_currency: "USD" },
  });

  const onSubmit = async (values: RegisterValues) => {
    setServerError(null);
    try {
      const res = await apiClient.post("/auth/register", values);
      setVerificationToken(res.data.verification_token);
      showToast("Account created! You can verify your email or sign in.", "success");
    } catch (err) {
      setServerError(getApiErrorMessage(err, "Registration failed"));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4 py-8">
      <div className="card w-full max-w-md p-8">
        <div className="mb-6 text-center">
          <h1 className="text-2xl font-bold text-slate-900">Create FinSight Account</h1>
          <p className="mt-1 text-sm text-slate-500">Start tracking finances, investments, and goals</p>
        </div>

        {serverError && (
          <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" role="alert">
            {serverError}
          </div>
        )}

        {verificationToken ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
              <p className="font-semibold">Registration complete!</p>
              <p className="mt-1 text-xs break-all">
                Verification token: <code className="font-mono">{verificationToken}</code>
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate(`/verify-email?token=${encodeURIComponent(verificationToken)}`)}
              className="btn-primary w-full"
            >
              Verify Email Now
            </button>
            <Link to="/login" className="btn-secondary w-full text-center">
              Go to Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="full_name" className="block text-sm font-medium text-slate-700 mb-1">
                Full name
              </label>
              <input id="full_name" className="input-field" placeholder="Jane Doe" {...register("full_name")} />
              {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>}
            </div>

            <div>
              <label htmlFor="reg_email" className="block text-sm font-medium text-slate-700 mb-1">
                Email address
              </label>
              <input id="reg_email" type="email" className="input-field" placeholder="jane@company.com" {...register("email")} />
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="reg_password" className="block text-sm font-medium text-slate-700 mb-1">
                Password
              </label>
              <input id="reg_password" type="password" className="input-field" placeholder="Min 8 chars, upper, lower, digit" {...register("password")} />
              {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
            </div>

            <div>
              <label htmlFor="preferred_currency" className="block text-sm font-medium text-slate-700 mb-1">
                Preferred Currency
              </label>
              <select id="preferred_currency" className="input-field" {...register("preferred_currency")}>
                {["USD", "EUR", "GBP", "INR", "CAD", "AUD", "JPY"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <button type="submit" disabled={isSubmitting} className="btn-primary w-full py-2.5">
              {isSubmitting ? "Creating account..." : "Create account"}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-slate-600">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-blue-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
