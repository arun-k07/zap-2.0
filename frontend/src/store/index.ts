import { configureStore } from '@reduxjs/toolkit';
import authReducer from './slices/authSlice';
import ipamReducer from './slices/ipamSlice';
import provisioningReducer from './slices/provisioningSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    ipam: ipamReducer,
    provisioning: provisioningReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
