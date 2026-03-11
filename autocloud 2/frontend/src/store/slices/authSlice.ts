import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { authService } from '@/services/authService';
import { LoginRequest, User } from '@/types';

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  loading: boolean;
  error: string | null;
  mfaRequired: boolean;
}

const initialState: AuthState = {
  accessToken: localStorage.getItem('ac_access_token'),
  refreshToken: localStorage.getItem('ac_refresh_token'),
  user: null,
  loading: false,
  error: null,
  mfaRequired: false,
};

export const login = createAsyncThunk(
  'auth/login',
  async (payload: LoginRequest, { rejectWithValue }) => {
    try {
      return await authService.login(payload);
    } catch (err: unknown) {
      const e = err as { message: string };
      return rejectWithValue(e.message ?? 'Login failed');
    }
  }
);

export const fetchCurrentUser = createAsyncThunk(
  'auth/fetchMe',
  async (_, { rejectWithValue }) => {
    try {
      return await authService.me();
    } catch (err: unknown) {
      const e = err as { message: string };
      return rejectWithValue(e.message);
    }
  }
);

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    logout(state) {
      state.accessToken = null;
      state.refreshToken = null;
      state.user = null;
      localStorage.removeItem('ac_access_token');
      localStorage.removeItem('ac_refresh_token');
    },
    setTokens(state, action: PayloadAction<{ accessToken: string; refreshToken: string }>) {
      state.accessToken = action.payload.accessToken;
      state.refreshToken = action.payload.refreshToken;
      localStorage.setItem('ac_access_token', action.payload.accessToken);
      localStorage.setItem('ac_refresh_token', action.payload.refreshToken);
    },
    clearError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(login.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(login.fulfilled, (state, action) => {
        state.loading = false;
        if (action.payload.mfa_required) {
          state.mfaRequired = true;
        } else {
          state.accessToken = action.payload.access_token;
          state.refreshToken = action.payload.refresh_token;
          localStorage.setItem('ac_access_token', action.payload.access_token);
          localStorage.setItem('ac_refresh_token', action.payload.refresh_token);
        }
      })
      .addCase(login.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })
      .addCase(fetchCurrentUser.fulfilled, (state, action) => {
        state.user = action.payload;
      });
  },
});

export const { logout, setTokens, clearError } = authSlice.actions;
export default authSlice.reducer;
