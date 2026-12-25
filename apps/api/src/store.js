import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand, UpdateCommand } from "@aws-sdk/lib-dynamodb";
import { SQSClient, SendMessageCommand, GetQueueUrlCommand } from "@aws-sdk/client-sqs";
import { S3Client, GetObjectCommand } from "@aws-sdk/client-s3";

const region = process.env.AWS_REGION || "us-east-1";
const endpoint = process.env.AWS_ENDPOINT_URL || undefined;

const common = {
  region,
  ...(endpoint ? { endpoint } : {}),
  credentials: process.env.AWS_ACCESS_KEY_ID
    ? {
        accessKeyId: process.env.AWS_ACCESS_KEY_ID,
        secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY || "test",
      }
    : undefined,
};

export const ddb = DynamoDBDocumentClient.from(new DynamoDBClient(common), {
  marshallOptions: { removeUndefinedValues: true },
});
export const sqs = new SQSClient(common);
// LocalStack (custom endpoint) needs path-style S3: http://localstack:4566/bucket/key
// instead of virtual-host style http://bucket.localstack:4566 (DNS fails in Docker).
export const s3 = new S3Client({ ...common, ...(endpoint ? { forcePathStyle: true } : {}) });

export const config = {
  port: Number(process.env.PORT || 3001),
  tableName: process.env.DDB_TABLE_SCANS || "linkkavach-scans-local",
  queueUrl: process.env.SQS_QUEUE_URL || "http://localhost:4566/000000000000/linkkavach-scan-queue",
  bucket: process.env.S3_SCREENSHOT_BUCKET || "linkkavach-screenshots-local",
  allowedOrigins: (process.env.ALLOWED_ORIGINS || "http://localhost:3000").split(",").map((s) => s.trim()).filter(Boolean),
  rateLimitWindowMs: Number(process.env.RATE_LIMIT_WINDOW_MS || 60000),
  rateLimitMax: Number(process.env.RATE_LIMIT_MAX_REQUESTS || 30),
  requestTimeoutMs: Number(process.env.REQUEST_TIMEOUT_MS || 10000),
};

export async function putScan(item) {
  await ddb.send(new PutCommand({ TableName: config.tableName, Item: item }));
}

export async function getScan(id) {
  const res = await ddb.send(new GetCommand({ TableName: config.tableName, Key: { scanId: id } }));
  return res.Item || null;
}

export async function markScanQueued(id) {
  await ddb.send(new UpdateCommand({
    TableName: config.tableName,
    Key: { scanId: id },
    UpdateExpression: "SET #s = :s, updatedAt = :u",
    ExpressionAttributeNames: { "#s": "status" },
    ExpressionAttributeValues: { ":s": "queued", ":u": new Date().toISOString() },
  }));
}

let resolvedQueueUrl = null;

export async function resolveQueueUrl() {
  if (resolvedQueueUrl) return resolvedQueueUrl;
  try {
    const res = await sqs.send(new GetQueueUrlCommand({
      QueueName: process.env.SQS_QUEUE_NAME || "linkkavach-scan-queue",
    }));
    resolvedQueueUrl = res.QueueUrl;
    return resolvedQueueUrl;
  } catch {
    return config.queueUrl; // fallback to configured URL
  }
}

export async function enqueueScan(message) {
  await sqs.send(new SendMessageCommand({
    QueueUrl: await resolveQueueUrl(),
    MessageBody: JSON.stringify(message),
  }));
}

export async function getScreenshot(key) {
  const res = await s3.send(new GetObjectCommand({
    Bucket: config.bucket,
    Key: key,
  }));
  return Buffer.from(await res.Body.transformToByteArray());
}
