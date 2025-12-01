#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { GameCoachStack } from '../lib/game-coach-stack';

const app = new cdk.App();

new GameCoachStack(app, 'GameCoachStack', {
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
  },
  description: 'GenAI Game Coach - Real-time gameplay feedback using AWS AI services',
});

app.synth();

