'use client';

import React from 'react';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export default function Icon(props: any) {
  // @ts-expect-error - ion-icon is a custom element not in JSX.IntrinsicElements
  return <ion-icon {...props} />;
}
