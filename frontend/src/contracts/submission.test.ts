import { expect, it } from 'vitest';
import cases from './submission-cases.json';
import { SubmissionView } from './v4';

it.each(cases)('submission DTO: $name', ({ valid, payload }) => {
  expect(SubmissionView.safeParse(payload).success).toBe(valid);
});
